
import logging
import time

from datetime import date, datetime, time as datetime_time, timedelta

from django.conf import settings
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from google import genai

from sales.models import SaleItem
from medicines.models import Medicine, MedicineBatch


logger = logging.getLogger(__name__)


# ==========================================
# Shared Date and Aggregation Helpers
# ==========================================

def _local_midnight(target_date):
    naive_datetime = datetime.combine(
        target_date,
        datetime_time.min
    )

    return timezone.make_aware(
        naive_datetime,
        timezone.get_current_timezone()
    )


def _get_sales_by_medicine(pharmacy_id, start_date, end_date):
    end_exclusive = end_date + timedelta(days=1)

    sales = (
        SaleItem.objects
        .filter(
            sale__pharmacy_id=pharmacy_id,
            medicine__pharmacy_id=pharmacy_id,
            sale__created_at__gte=_local_midnight(start_date),
            sale__created_at__lt=_local_midnight(end_exclusive)
        )
        .values('medicine_id')
        .annotate(total_quantity=Sum('quantity'))
    )

    return {
        item['medicine_id']: item['total_quantity'] or 0
        for item in sales
    }


def _get_current_stock_by_medicine(pharmacy_id, today):
    stock_data = (
        MedicineBatch.objects
        .filter(
            medicine__pharmacy_id=pharmacy_id,
            medicine__is_active=True,
            is_active=True,
            expiry_date__gte=today,
            quantity__gt=0
        )
        .values('medicine_id')
        .annotate(total_quantity=Sum('quantity'))
    )

    return {
        item['medicine_id']: item['total_quantity'] or 0
        for item in stock_data
    }


# ==========================================
# 1. Monthly Medicine Sales
# ==========================================

def get_monthly_medicine_sales(
    pharmacy_id,
    medicine_id,
    months=6,
    exclude_current_month=False
):
    if (
        not isinstance(months, int)
        or isinstance(months, bool)
        or months < 1
    ):
        raise ValueError('months must be a positive integer.')

    if not isinstance(exclude_current_month, bool):
        raise ValueError(
            'exclude_current_month must be a boolean.'
        )

    today = timezone.localdate()
    current_month = today.replace(day=1)

    # When forecasting, use completed calendar months only.
    if exclude_current_month:
        end_month = current_month
    else:
        end_month = date(
            current_month.year + (
                1 if current_month.month == 12 else 0
            ),
            1 if current_month.month == 12 else current_month.month + 1,
            1
        )

    end_month_index = (
        end_month.year * 12 + end_month.month - 1
    )

    first_month_index = end_month_index - months

    first_year, first_remainder = divmod(
        first_month_index,
        12
    )

    first_month = date(
        first_year,
        first_remainder + 1,
        1
    )

    sales_data = (
        SaleItem.objects
        .filter(
            sale__pharmacy_id=pharmacy_id,
            medicine_id=medicine_id,
            medicine__pharmacy_id=pharmacy_id,
            sale__created_at__gte=_local_midnight(first_month),
            sale__created_at__lt=_local_midnight(end_month)
        )
        .annotate(
            month=TruncMonth(
                'sale__created_at',
                tzinfo=timezone.get_current_timezone()
            )
        )
        .values('month')
        .annotate(total_quantity=Sum('quantity'))
        .order_by('month')
    )

    sales_by_month = {
        item['month'].strftime('%Y-%m'): (
            item['total_quantity'] or 0
        )
        for item in sales_data
    }

    result = []

    for offset in range(months):
        month_index = first_month_index + offset
        year, remainder = divmod(month_index, 12)
        month_number = remainder + 1
        month_key = f'{year}-{month_number:02d}'

        result.append({
            'month': month_key,
            'quantity_sold': sales_by_month.get(month_key, 0)
        })

    return result


# ==========================================
# 2. Demand Prediction
# ==========================================

def calculate_demand_prediction(monthly_sales):
    def failure(message, available_sales_months=0):
        return {
            'success': False,
            'message': message,
            'available_sales_months': available_sales_months
        }

    if not isinstance(monthly_sales, list):
        return failure('Monthly sales data must be a list.')

    if len(monthly_sales) < 3:
        return failure(
            'At least 3 months of calendar sales data is required.'
        )

    parsed_records = []
    parsed_month_indexes = []

    for item in monthly_sales:
        if not isinstance(item, dict):
            return failure(
                'Each monthly sales record must be a dictionary.'
            )

        if 'month' not in item or 'quantity_sold' not in item:
            return failure(
                'Each monthly sales record must contain '
                'month and quantity_sold.'
            )

        month_value = item['month']
        quantity = item['quantity_sold']

        if not isinstance(month_value, str):
            return failure('Month must use YYYY-MM format.')

        try:
            parsed_month = datetime.strptime(
                month_value,
                '%Y-%m'
            ).date()

            if parsed_month.strftime('%Y-%m') != month_value:
                return failure('Month must use valid YYYY-MM format.')

        except ValueError:
            return failure('Month must use valid YYYY-MM format.')

        if (
            isinstance(quantity, bool)
            or not isinstance(quantity, int)
        ):
            return failure(
                'Sales quantity must be a non-negative integer.'
            )

        if quantity < 0:
            return failure('Sales quantity cannot be negative.')

        month_index = (
            parsed_month.year * 12 + parsed_month.month
        )

        parsed_month_indexes.append(month_index)

        parsed_records.append({
            'month': month_value,
            'quantity_sold': quantity
        })

    # Months must be consecutive and chronological.
    for index in range(1, len(parsed_month_indexes)):
        if (
            parsed_month_indexes[index]
            != parsed_month_indexes[index - 1] + 1
        ):
            return failure(
                'Monthly sales records must contain consecutive '
                'calendar months in chronological order.'
            )

    months_with_sales = sum(
        1
        for item in parsed_records
        if item['quantity_sold'] > 0
    )

    if months_with_sales < 3:
        return failure(
            'At least 3 different months with actual sales are required.',
            months_with_sales
        )

    last_three = parsed_records[-3:]

    quantities = [
        item['quantity_sold']
        for item in last_three
    ]

    # Round up using integer arithmetic.
    predicted_quantity = (sum(quantities) + 2) // 3

    return {
        'success': True,
        'predicted_quantity': predicted_quantity,
        'model_name': '3-Month Moving Average',
        'based_on_months': 3,
        'available_sales_months': months_with_sales
    }


# ==========================================
# 3. Expiry Risk Analysis
# ==========================================

def analyze_expiry_risks(pharmacy_id):
    today = timezone.localdate()

    batches = (
        MedicineBatch.objects
        .filter(
            medicine__pharmacy_id=pharmacy_id,
            medicine__is_active=True,
            is_active=True,
            quantity__gt=0
        )
        .select_related('medicine')
        .order_by('expiry_date')
    )

    results = []

    for batch in batches:
        days_remaining = (batch.expiry_date - today).days

        if days_remaining < 0:
            risk_level = 'expired'
            recommendation = 'Remove expired stock immediately.'
        elif days_remaining <= 30:
            risk_level = 'high'
            recommendation = 'Prioritize selling this batch.'
        elif days_remaining <= 90:
            risk_level = 'medium'
            recommendation = 'Monitor this batch closely.'
        else:
            risk_level = 'low'
            recommendation = 'Stock is within a safe expiry period.'

        results.append({
            'medicine': batch.medicine.name,
            'batch_number': batch.batch_number,
            'quantity': batch.quantity,
            'expiry_date': batch.expiry_date,
            'days_remaining': days_remaining,
            'risk_level': risk_level,
            'recommendation': recommendation
        })

    return results


# ==========================================
# 4. Slow Moving Medicines
# ==========================================

def analyze_slow_moving_medicines(pharmacy_id):
    today = timezone.localdate()
    start_date = today - timedelta(days=89)

    medicines = (
        Medicine.objects
        .filter(
            pharmacy_id=pharmacy_id,
            is_active=True
        )
        .only('id', 'name')
        .order_by('name')
    )

    stock = _get_current_stock_by_medicine(pharmacy_id, today)
    sales = _get_sales_by_medicine(
        pharmacy_id,
        start_date,
        today
    )

    results = []

    for medicine in medicines:
        current_stock = stock.get(medicine.id, 0)
        sold_quantity = sales.get(medicine.id, 0)

        if current_stock > 0 and sold_quantity <= 5:
            results.append({
                'medicine': medicine.name,
                'current_stock': current_stock,
                'sold_last_90_days': sold_quantity,
                'status': (
                    'non_moving'
                    if sold_quantity == 0
                    else 'slow_moving'
                ),
                'recommendation': (
                    'Review purchasing and promotion strategy.'
                )
            })

    return results


# ==========================================
# 5. Overstock Medicines
# ==========================================

def analyze_overstock_medicines(pharmacy_id):
    today = timezone.localdate()
    start_date = today - timedelta(days=89)

    medicines = (
        Medicine.objects
        .filter(
            pharmacy_id=pharmacy_id,
            is_active=True
        )
        .only('id', 'name')
        .order_by('name')
    )

    stock = _get_current_stock_by_medicine(pharmacy_id, today)
    sales = _get_sales_by_medicine(
        pharmacy_id,
        start_date,
        today
    )

    results = []

    for medicine in medicines:
        current_stock = stock.get(medicine.id, 0)
        sold_quantity = sales.get(medicine.id, 0)

        if current_stock <= 0 or sold_quantity <= 5:
            continue

        average_monthly_sales = sold_quantity / 3
        estimated_months = (
            current_stock / average_monthly_sales
        )

        if estimated_months > 3:
            results.append({
                'medicine': medicine.name,
                'current_stock': current_stock,
                'sold_last_90_days': sold_quantity,
                'average_monthly_sales': round(
                    average_monthly_sales,
                    2
                ),
                'estimated_months_of_stock': round(
                    estimated_months,
                    2
                ),
                'status': 'overstock',
                'recommendation': (
                    'Reduce future purchases and review stock levels.'
                )
            })

    return results


# ==========================================
# 6. Low Stock Risk
# ==========================================

def analyze_low_stock_risks(pharmacy_id):
    today = timezone.localdate()
    start_date = today - timedelta(days=29)

    medicines = (
        Medicine.objects
        .filter(
            pharmacy_id=pharmacy_id,
            is_active=True
        )
        .only('id', 'name', 'reorder_level')
        .order_by('name')
    )

    stock = _get_current_stock_by_medicine(pharmacy_id, today)
    sales = _get_sales_by_medicine(
        pharmacy_id,
        start_date,
        today
    )

    results = []

    for medicine in medicines:
        current_stock = stock.get(medicine.id, 0)
        sold_quantity = sales.get(medicine.id, 0)

        average_daily_sales = sold_quantity / 30
        estimated_days = None

        if average_daily_sales > 0:
            estimated_days = current_stock / average_daily_sales

        if current_stock <= medicine.reorder_level:
            risk_level = 'high'

        elif estimated_days is not None:
            if estimated_days <= 7:
                risk_level = 'high'
            elif estimated_days <= 15:
                risk_level = 'medium'
            elif estimated_days <= 30:
                risk_level = 'low'
            else:
                continue

        else:
            continue

        results.append({
            'medicine': medicine.name,
            'current_stock': current_stock,
            'reorder_level': medicine.reorder_level,
            'sold_last_30_days': sold_quantity,
            'average_daily_sales': round(
                average_daily_sales,
                2
            ),
            'estimated_days_remaining': (
                round(estimated_days, 2)
                if estimated_days is not None
                else None
            ),
            'risk_level': risk_level,
            'recommendation': (
                'Purchase stock urgently.'
                if risk_level == 'high'
                else 'Plan a stock replenishment.'
            )
        })

    return results


# ==========================================
# 7. Gemini Business Assistant
# ==========================================

def ask_gemini(question):
    """
    Send a question to Gemini.

    Returns:
        Success:
            {
                'success': True,
                'answer': 'Generated answer'
            }

        Failure:
            {
                'success': False,
                'error': 'Error description'
            }
    """

    if not isinstance(question, str) or not question.strip():
        return {
            'success': False,
            'error': 'Please provide a valid question.'
        }

    api_key = getattr(settings, 'GEMINI_API_KEY', None)

    if not api_key:
        logger.error('GEMINI_API_KEY is missing.')

        return {
            'success': False,
            'error': 'Gemini API key is not configured.'
        }

    model_name = getattr(
        settings,
        'GEMINI_MODEL',
        'gemini-3.5-flash-lite'
    )

    try:
        client = genai.Client(
            api_key=api_key,
            http_options={'timeout': 60000}
        )

    except Exception:
        logger.exception('Failed to initialize Gemini client.')

        return {
            'success': False,
            'error': 'AI assistant is currently unavailable.'
        }

    try:
        for attempt in range(2):

            try:
                interaction = client.interactions.create(
                    model=model_name,
                    input=question.strip()
                )

                answer = interaction.output_text

                if answer and answer.strip():
                    return {
                        'success': True,
                        'answer': answer.strip()
                    }

                logger.warning('Gemini returned an empty response.')

                return {
                    'success': False,
                    'error': 'AI assistant could not generate a response.'
                }

            except Exception:
                logger.exception(
                    'Gemini request failed. Attempt %s/2.',
                    attempt + 1
                )

                if attempt == 0:
                    time.sleep(2)

        return {
            'success': False,
            'error': 'AI assistant is temporarily unavailable.'
        }

    finally:
        try:
            client.close()

        except Exception:
            logger.warning(
                'Failed to close Gemini client cleanly.',
                exc_info=True
            )
