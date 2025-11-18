from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from .models import Product1, CartItem

@receiver(pre_save, sender=CartItem)
def track_previous_quantity(sender, instance, **kwargs):
    if instance.pk:
        previous_item = CartItem.objects.get(pk=instance.pk)
        instance.previous_quantity = previous_item.quantity
        print(f"Previous quantity for {instance.product.name}: {instance.previous_quantity}")
    else:
        instance.previous_quantity = 0
        print(f"New cart item for {instance.product.name}")

@receiver(post_save, sender=CartItem)
def update_stock_on_save(sender, instance, created, **kwargs):
    product = instance.product
    if created:
        product.stock_quantity -= instance.quantity
        print(f"Stock reduced for {product.name} by {instance.quantity}. New stock: {product.stock_quantity}")
    else:
        quantity_difference = instance.quantity - instance.previous_quantity
        product.stock_quantity -= quantity_difference
        print(f"Stock adjusted for {product.name} by {quantity_difference}. New stock: {product.stock_quantity}")
    product.save()

@receiver(post_delete, sender=CartItem)
def update_stock_on_delete(sender, instance, **kwargs):
    product = instance.product
    product.stock_quantity += instance.quantity
    product.save()
    print(f"Stock increased for {product.name} by {instance.quantity}. New stock: {product.stock_quantity}")
