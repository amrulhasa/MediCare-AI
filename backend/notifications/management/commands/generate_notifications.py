
from django.core.management.base import BaseCommand

from pharmacy.models import Pharmacy
from notifications.services import generate_pharmacy_notifications


class Command(BaseCommand):

    help = 'Generate automatic notifications for all approved active pharmacies'

    def handle(self, *args, **kwargs):

        pharmacies = Pharmacy.objects.filter(
            status='approved',
            is_active=True,
        )

        success_count = 0
        error_count = 0

        for pharmacy in pharmacies:

            try:
                generate_pharmacy_notifications(pharmacy)

                success_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f'Notifications generated for {pharmacy.name}'
                    )
                )

            except Exception as error:

                error_count += 1

                self.stderr.write(
                    self.style.ERROR(
                        f'Failed for {pharmacy.name}: {error}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Completed. Successful pharmacies: {success_count}, '
                f'Failed pharmacies: {error_count}'
            )
        )
