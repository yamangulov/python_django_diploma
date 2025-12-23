from celery import shared_task
from django.utils import timezone
import random
import time
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_payment_async(self, order_id, payment_number, payment_type='card'):
    from orders.models import Order, Payment

    try:
        logger.info(f"Начало обработки платежа для заказа {order_id}")

        order = Order.objects.get(id=order_id)
        payment, created = Payment.objects.get_or_create(order=order)
        payment.status = 'pending'
        payment.save()

        time.sleep(random.uniform(2, 5))

        number_int = int(payment_number)
        is_even = number_int % 2 == 0
        ends_with_zero = payment_number.endswith('0')

        if is_even and not ends_with_zero:
            payment.status = 'success'
            order.status = 'paid'
            order.save()
            return {'status': 'success', 'order_id': order_id}
        else:
            error_messages = [
                'Недостаточно средств', 'Карта заблокирована',
                'Превышен лимит', 'Ошибка связи с банком'
            ]
            payment.status = 'failed'
            payment.error_message = random.choice(error_messages)
            payment.save()
            return {'status': 'failed', 'order_id': order_id}

    except Exception as e:
        logger.exception(f"Ошибка обработки платежа для заказа {order_id}")
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=10)
        return {'status': 'error', 'order_id': order_id}