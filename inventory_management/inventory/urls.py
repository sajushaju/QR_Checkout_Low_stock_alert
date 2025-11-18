"""
URL configuration for EMS_SITE project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.urls import path





from django.urls import path
from . import views, qrcode

urlpatterns = [



    path('', qrcode.product_list, name='product_list'),
    path('scanner/', qrcode.scanner_view, name='scanner'),
      # URL for confirming order

    path('add_to_cart/', qrcode.add_to_cart, name='add_to_cart'),
    path('generate_checkout_qr/', qrcode.generate_checkout_qr, name='generate_checkout_qr'),
    path('scan_checkout_qr/', qrcode.scan_checkout_qr, name='scan_checkout_qr'),
    path('products/<int:product_id>/', qrcode.product_detail, name='product_detail'),


    path('conform', qrcode.cart_review_page, name='conform'),
    path('cart/delete/', qrcode.delete_cart_item, name='delete_cart_item'),  # Ensure this line exists

    path('cart/review/', qrcode.review_cart, name='review_cart'),
    path('cart/update_quantity/', qrcode.update_quantity, name='update_quantity'),
    path('cart_item_count/', qrcode.cart_item_count_ajax, name='cart_item_count_ajax'),

    path('process_qr/', views.process_qr, name='process_qr'),
    path('process/', views.process_view, name='process'),



    path('base/', views.baseview, name='base'),
    #------------------------------user-----------------------------------
    path('manager-register', views.register_manager, name='manager_register'),
    path('staff-register', views.register_staff, name='staff_register'),
    path('admin_dashboard', views.admin_dashboard, name='admin_dashboard'),
    path('manager_dashboard', views.manager_dashboard, name='manager_dashboard'),
    path('staff_dashboard', views.staff_dashboard, name='staff_dashboard'),

    path('login/', views.login_view, name='login'),
    path('logout', views.logout_view, name='logout'),

    path('staff-management/', views.staffManagement, name='staff-management'),
    path('staff-display/', views.staffDisplay, name='staff-display'),
    path('manager-display/', views.managerDisplay, name='manager-display'),

    path('staff-delete/<int:id>', views.deleteStaff, name='staff-delete'),
    path('change-password/<int:user_id>/', views.change_password, name='change-password'),

    path('edit-user/<int:user_id>/', views.edit_user, name='edit_user'),



    path('list-staff/', views.list_staff, name='list_staff'),
    path('edit-staff/<int:staff_id>/', views.edit_staff, name='edit_staff'),
    path('delete-staff/<int:staff_id>/', views.delete_staff, name='delete_staff'),

#---------------------------------Category urls-------------------------------------------------------------

    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.add_category, name='add_category'),
    path('categories/<int:pk>/edit/', views.edit_category, name='edit_category'),
    path('categories/<int:pk>/delete/', views.delete_category, name='delete_category'),

#---------------------------------Products urls-------------------------------------------------------------

    path('products/', views.product_list, name='product'),
    path('products/create/', views.create_product, name='create_product'),
    path('products/update/<int:pk>/', views.update_product, name='update_product'),
    path('products/delete/<int:pk>/', views.delete_product, name='delete_product'),

    path('products/adjust-stock/<int:pk>/', views.adjust_stock, name='adjust_stock'),
    path('low_stock_items/', views.low_stock_items, name='low_stock_items'),
    path('nearing_expiration_products/', views.nearing_expiration_products, name='nearing_expiration_products'),
    path('activate-offer/<int:product_id>/', views.activate_offer, name='activate_offer'),

    # New path
    path('expired_products/', views.expired_products, name='expired_products'),
    path('delete-expired-product/<int:product_id>/', views.delete_expired_product, name='delete_expired_product'),

    path('all_notifications/', views.all_notifications, name='all_notifications'),
    path('mark_as_read/<int:notification_id>/', views.mark_notification_as_read, name='mark_as_read'),
    path('reorder-list/', views.reorder_list, name='reorder_list'),

    #---------------------------------Supplier  urls-------------------------------------------------------------


    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/add/', views.supplier_add, name='supplier_add'),
    path('suppliers/<int:pk>/', views.supplier_view, name='supplier_view'),
    path('suppliers/<int:pk>/edit/', views.supplier_edit, name='supplier_edit'),
    path('suppliers/<int:pk>/delete/', views.supplier_delete, name='supplier_delete'),


    path('scan/', views.staff_scanner_view, name='scan'),  # URL for scanning the QR code


    path('scan_customer_qr/', views.scan_customer_qr, name='scan_customer_qr'),  # URL for scanning the QR code
    path('finalize-transaction/', views.finalize_transaction, name='finalize_transaction'),  # URL for finalizing the transaction
    path('billing_page/', views.billing_page, name='billing_page'),

    # ---------------------------------Report  urls-------------------------------------------------------------

    path('generate-report/', views.generate_report, name='generate_report'),
    path('view-reports/', views.view_reports, name='view_reports'),
    path('report-admin', views.report_view_admin, name='report_admin'),
    path('reports/<int:report_id>/handle/', views.handle_report_admin, name='handle_report'),

    path('offer-checker/', views.offer_checker, name='offer_checker'),
    path('check-offer/<int:product_id>/', views.check_offer, name='check_offer'),
    path('stockout',views.outofstock,name='stockout'),

    path('mark-notifications-read/', views.mark_notifications_read, name='mark_notifications_read'),
    path('mark_notification_as_read/<int:notification_id>/', views.mark_notification_as_read,
         name='mark_notification_as_read'),

]
