
# ==========================================
# 9. AI API Permission and Tenant Isolation Tests
# ==========================================

from rest_framework.test import APIClient


class AIAPISecurityTests(AIEngineTestBase):

    FEATURE_ENDPOINTS = {
        'demand_prediction': {
            'url': '/api/ai/demand-prediction/',
            'method': 'get',
            'allowed_roles': {
                'pharmacy_owner',
                'manager',
                'inventory_manager',
            },
        },
        'forecast_history': {
            'url': '/api/ai/demand-prediction-history/',
            'method': 'get',
            'allowed_roles': {
                'pharmacy_owner',
                'manager',
                'inventory_manager',
            },
        },
        'expiry_risk': {
            'url': '/api/ai/expiry-risk-analysis/',
            'method': 'get',
            'allowed_roles': {
                'pharmacy_owner',
                'manager',
                'pharmacist',
                'inventory_manager',
            },
        },
        'slow_moving': {
            'url': '/api/ai/slow-moving-medicines/',
            'method': 'get',
            'allowed_roles': {
                'pharmacy_owner',
                'manager',
                'inventory_manager',
            },
        },
        'overstock': {
            'url': '/api/ai/overstock-medicines/',
            'method': 'get',
            'allowed_roles': {
                'pharmacy_owner',
                'manager',
                'inventory_manager',
            },
        },
        'low_stock_risk': {
            'url': '/api/ai/low-stock-risks/',
            'method': 'get',
            'allowed_roles': {
                'pharmacy_owner',
                'manager',
                'pharmacist',
                'inventory_manager',
            },
        },
        'business_assistant': {
            'url': '/api/ai/business-assistant/',
            'method': 'post',
            'allowed_roles': {
                'pharmacy_owner',
                'manager',
            },
        },
    }

    ALL_ROLES = {
        'platform_admin',
        'pharmacy_owner',
        'manager',
        'pharmacist',
        'cashier',
        'inventory_manager',
        'accountant',
    }

    def setUp(self):
        super().setUp()

        self.client = APIClient()

        self.medicine = self.create_medicine(
            name='Own Pharmacy Medicine'
        )

    def create_role_user(self, role, pharmacy=None):
        username = f'ai_api_{role}'

        return User.objects.create_user(
            username=username,
            email=f'{username}@example.com',
            password='TestPassword123!',
            role=role,
            pharmacy=pharmacy,
        )

    def make_request(self, endpoint, method, medicine_id=None):
        if method == 'get':
            params = {}

            if medicine_id is not None:
                params['medicine_id'] = medicine_id

            return self.client.get(endpoint, params)

        return self.client.post(
            endpoint,
            {'question': 'Analyze my pharmacy business.'},
            format='json',
        )

    def test_complete_ai_feature_role_permission_matrix(self):
        """
        Every AI endpoint must allow only its configured roles.
        All other roles must receive HTTP 403.
        """

        with patch(
            'ai_engine.views.ask_gemini',
            return_value='Test AI response',
        ):
            for role in self.ALL_ROLES:

                # Platform admin is deliberately not assigned
                # to a pharmacy. All other roles use the approved
                # test pharmacy.
                pharmacy = (
                    None
                    if role == 'platform_admin'
                    else self.pharmacy
                )

                user = self.create_role_user(
                    role=role,
                    pharmacy=pharmacy,
                )

                self.client.force_authenticate(user=user)

                for feature, config in self.FEATURE_ENDPOINTS.items():

                    with self.subTest(
                        role=role,
                        feature=feature,
                    ):
                        response = self.make_request(
                            endpoint=config['url'],
                            method=config['method'],
                            medicine_id=self.medicine.id,
                        )

                        if role in config['allowed_roles']:
                            self.assertNotEqual(
                                response.status_code,
                                403,
                                msg=(
                                    f'{role} should access '
                                    f'{feature}, but received '
                                    f'403. Response: '
                                    f'{getattr(response, "data", None)}'
                                ),
                            )
                        else:
                            self.assertEqual(
                                response.status_code,
                                403,
                                msg=(
                                    f'{role} must not access '
                                    f'{feature}. Received: '
                                    f'{response.status_code}'
                                ),
                            )

    def test_unauthenticated_user_cannot_access_ai(self):
        response = self.client.get(
            '/api/ai/expiry-risk-analysis/'
        )

        self.assertEqual(response.status_code, 401)

    def test_user_without_pharmacy_cannot_access_ai(self):
        user = self.create_role_user(
            role='manager',
            pharmacy=None,
        )

        self.client.force_authenticate(user=user)

        response = self.client.get(
            '/api/ai/expiry-risk-analysis/'
        )

        self.assertEqual(response.status_code, 403)

    def test_unapproved_pharmacy_cannot_access_ai(self):
        self.pharmacy.status = 'pending'
        self.pharmacy.save(update_fields=['status'])

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            '/api/ai/expiry-risk-analysis/'
        )

        self.assertEqual(response.status_code, 403)

    def test_rejected_pharmacy_cannot_access_ai(self):
        self.pharmacy.status = 'rejected'
        self.pharmacy.save(update_fields=['status'])

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            '/api/ai/expiry-risk-analysis/'
        )

        self.assertEqual(response.status_code, 403)

    def test_suspended_pharmacy_cannot_access_ai(self):
        self.pharmacy.status = 'suspended'
        self.pharmacy.save(update_fields=['status'])

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            '/api/ai/expiry-risk-analysis/'
        )

        self.assertEqual(response.status_code, 403)

    def test_inactive_pharmacy_cannot_access_ai(self):
        self.pharmacy.is_active = False
        self.pharmacy.save(update_fields=['is_active'])

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            '/api/ai/expiry-risk-analysis/'
        )

        self.assertEqual(response.status_code, 403)

    def test_demand_prediction_rejects_other_pharmacy_medicine(self):
        other_medicine = self.create_medicine(
            name='Private Other Pharmacy Medicine',
            pharmacy=self.other_pharmacy,
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            '/api/ai/demand-prediction/',
            {'medicine_id': other_medicine.id},
        )

        self.assertEqual(response.status_code, 404)

    def test_demand_prediction_rejects_invalid_medicine_id(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            '/api/ai/demand-prediction/',
            {'medicine_id': 'invalid-id'},
        )

        self.assertEqual(response.status_code, 404)

    def test_forecast_history_is_isolated_by_pharmacy(self):
        other_medicine = self.create_medicine(
            name='Other Pharmacy Forecast Medicine',
            pharmacy=self.other_pharmacy,
        )

        own_forecast = MedicineDemandForecast.objects.create(
            pharmacy=self.pharmacy,
            medicine=self.medicine,
            forecast_month=self.today.replace(day=1),
            predicted_quantity=50,
        )

        other_forecast = MedicineDemandForecast.objects.create(
            pharmacy=self.other_pharmacy,
            medicine=other_medicine,
            forecast_month=self.today.replace(day=1),
            predicted_quantity=999,
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            '/api/ai/demand-prediction-history/'
        )

        self.assertEqual(response.status_code, 200)

        history = response.data['history']

        forecast_ids = {
            item['medicine_id']
            for item in history
        }

        self.assertIn(
            own_forecast.medicine_id,
            forecast_ids,
        )

        self.assertNotIn(
            other_forecast.medicine_id,
            forecast_ids,
        )

    @patch(
        'ai_engine.views.ask_gemini',
        return_value='Test pharmacy analysis.',
    )
    def test_business_assistant_uses_only_own_pharmacy_data(
        self,
        mock_gemini,
    ):
        other_medicine = self.create_medicine(
            name='Private Other Pharmacy Medicine',
            pharmacy=self.other_pharmacy,
        )

        self.create_batch(
            self.medicine,
            batch_number='OWN-AI-BATCH',
            quantity=40,
        )

        self.create_batch(
            other_medicine,
            batch_number='OTHER-AI-BATCH',
            quantity=900,
        )

        self.create_sale_item(
            self.medicine,
            quantity=2,
            invoice_number='OWN-AI-INVOICE',
        )

        self.create_sale_item(
            other_medicine,
            quantity=90,
            invoice_number='OTHER-AI-INVOICE',
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            '/api/ai/business-assistant/',
            {
                'question': 'Analyze my pharmacy inventory.',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 200)

        pharmacy_data = response.data['pharmacy_data']

        self.assertEqual(
            pharmacy_data['total_sales'],
            1,
        )

        medicine_names = {
            item['medicine']
            for item in pharmacy_data['stock_information']
        }

        self.assertIn(
            'Own Pharmacy Medicine',
            medicine_names,
        )

        self.assertNotIn(
            'Private Other Pharmacy Medicine',
            medicine_names,
        )

        prompt = mock_gemini.call_args.args[0]

        self.assertIn(
            'Own Pharmacy Medicine',
            prompt,
        )

        self.assertNotIn(
            'Private Other Pharmacy Medicine',
            prompt,
        )

    @patch(
        'ai_engine.views.ask_gemini',
        return_value='Test response.',
    )
    def test_business_assistant_rejects_empty_question(
        self,
        mock_gemini,
    ):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            '/api/ai/business-assistant/',
            {'question': '   '},
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        mock_gemini.assert_not_called()

    @patch(
        'ai_engine.views.ask_gemini',
        return_value='Test response.',
    )
    def test_business_assistant_rejects_question_over_2000_characters(
        self,
        mock_gemini,
    ):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            '/api/ai/business-assistant/',
            {'question': 'A' * 2001},
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        mock_gemini.assert_not_called()
