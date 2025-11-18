
from django.db import models
import qrcode
from io import BytesIO
from django.core.files import File
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import date
import json




class CustomUser(AbstractUser):
    is_admin = models.BooleanField(default=False)
    is_manager = models.BooleanField(default=False)
    is_staff_user = models.BooleanField(default=False)


class Supplier(models.Model):
    name = models.CharField(max_length=255)
    contact_number = models.CharField(max_length=15, blank=True, help_text="Supplier's contact number")
    email = models.EmailField(blank=True, help_text="Supplier's email address")
    address = models.TextField(blank=True, help_text="Optional suppliers address")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

#
# class Category(models.Model):
#     name = models.CharField(max_length=255, unique=True)
#     description = models.TextField(blank=True, help_text="Optional description for the category.")
#     created_at = models.DateTimeField(auto_now_add=True)
#
#     def __str__(self):
#         return self.name

class Category(models.Model):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True, help_text="Optional description for the category.")
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='subcategories')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name

    @property
    def is_subcategory(self):
        return self.parent is not None



class Product1(models.Model):
    # Product Details
    name = models.CharField(max_length=255)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField(blank=True, help_text="Brief description of the products.")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField()
    low_stock_threshold = models.PositiveIntegerField(default=10, help_text="Stock level to trigger low stock alerts.")
    expire_date = models.DateField(null=True, blank=True, help_text="Optional expiration date for the products.")
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)

    # QR Code
    qr_code = models.ImageField(upload_to='qrcodes/', blank=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True, help_text="Mark products as active or inactive.")
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # Discount field

    def save(self, *args, **kwargs):
        if not self.pk:  # Generate QR code only for new products
            super().save(*args, **kwargs)

        product_data = {'product_id': self.id, 'name': self.name, 'price': float(self.price)}
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(json.dumps(product_data))
        qr.make(fit=True)
        img = qr.make_image(fill='black', back_color='white')

        buffer = BytesIO()
        img.save(buffer)
        self.qr_code.save(f'{self.name}_qr.png', File(buffer), save=False)

        super().save(*args, **kwargs)

    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.low_stock_threshold

    @property
    def discounted_price(self):
        return self.price * (1 - self.discount / 100)

    def clean(self):
        if self.discount > 100 or self.discount < 0:
            raise ValidationError('Discount must be between 0 and 100%.')
        if self.expire_date and self.expire_date < date.today():
            raise ValidationError('Expire date cannot be in the past.')

    def __str__(self):
        return self.name


class CartItem(models.Model):
    product = models.ForeignKey(Product1, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=0)


class CheckoutQR(models.Model):
    qr_code = models.ImageField(upload_to='checkout_qrcodes/', blank=True)
    cart_data = models.JSONField()  # Stores the cart's data as JSON
    created_at = models.DateTimeField(auto_now_add=True)

class Notification(models.Model):
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(default=timezone.now)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return self.message



class Reorder(models.Model):
    product = models.ForeignKey('Product1', on_delete=models.CASCADE, related_name='reorders')
    quantity = models.PositiveIntegerField()
    requested_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reorders')
    requested_at = models.DateTimeField(auto_now_add=True)
    supplier_notified = models.BooleanField(default=False)

    def __str__(self):
        return f"Reorder {self.quantity} of {self.product.name} by {self.requested_by.username}"


class Report(models.Model):
    REPORT_TYPES = [
        ('inventory', 'Inventory Levels'),
        ('stockouts', 'Stockouts'),
        ('replenishment', 'Replenishment'),
        ('category', 'Product Category'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    report_type = models.CharField(max_length=20, choices=REPORT_TYPES, default='inventory')
    created_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reports')
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    content = models.TextField(blank=True, null=True)  # Optional: Store JSON or detailed report content

    def __str__(self):
        return f"{self.get_report_type_display()} - {self.status} - {self.created_by.username}"
