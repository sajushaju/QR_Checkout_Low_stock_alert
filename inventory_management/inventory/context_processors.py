from .models import CartItem
from django.db.models import Sum

def cart_item_count(request):
    total_items = CartItem.objects.aggregate(total_quantity=Sum('quantity'))['total_quantity'] or 0
    return {'cart_item_count': total_items}


from .models import Notification
from datetime import date


def notifications_processor(request):
    # Get today's date
    today = date.today()

    # Today's notifications (e.g., low stock, out of stock, or expired today)
    today_notifications = Notification.objects.filter(
        created_at__date=today, is_read=False
    )

    # Count unread notifications
    unread_count = today_notifications.count()

    return {
        'notifications': today_notifications,  # Notifications for today
        'notification_count': unread_count,  # Total count of today's notifications
    }
