from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from . models import Product1,CartItem,CheckoutQR,Category,Supplier,CustomUser,Notification

admin.site.register(Product1)
admin.site.register(CartItem)
admin.site.register(CheckoutQR)
admin.site.register(Category)
admin.site.register(Supplier)
admin.site.register(Notification)




@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_admin', 'is_manager', 'is_staff_user')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'password1', 'password2', 'is_admin', 'is_manager', 'is_staff_user'),
        }),
    )
