
from django.db.models import Count, Q,F
from datetime import date,timedelta
from django.utils import timezone
from .decorators import admin_required, manager_required, staff_required

from django.contrib.auth import login, authenticate, logout, update_session_auth_hash

from .forms import CustomAuthenticationForm, ReportForm

from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse, Http404

from .models import Supplier, Report
from .forms import SupplierForm

from .forms import AdminRegistrationForm, ManagerRegistrationForm, StaffRegistrationForm, ChangepasswordForm, \
    ManagerEditForm, StaffEditForm, CategoryForm, StockAdjustmentForm

from django.contrib.auth.decorators import login_required

from .models import CustomUser, Category, Notification, Reorder

from django.views.decorators.csrf import csrf_exempt
from .models import Product1


@csrf_exempt
def process_qr(request):
    if request.method == 'POST':
        try:
            # Get the JSON data from the request body
            data = json.loads(request.body)
            products = data.get("products", [])

            # Process the list of products
            if not products:
                return JsonResponse({"error": "No products received"}, status=400)

            # Example: You can now process the products (e.g., fetch from DB or display them)
            processed_products = []
            for product in products:
                # Here you could interact with your database to fetch details, if needed
                processed_products.append({"products": product, "status": "processed"})

            # Return the processed products as a response
            return JsonResponse({"message": "Products processed successfully", "products": processed_products})

        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format"}, status=400)
    else:
        return JsonResponse({"error": "Invalid HTTP method. Use POST."}, status=400)
def process_view(request):
    return render(request,'process.html')

def baseview(request):
    return render(request,'base.html')


#--------------------------------------------user authentication----------------------------------



# Admin creates Manager accounts
@login_required
def register_manager(request):
    if not request.user.is_admin:
        return redirect('unauthorized')  # Redirect if unauthorized
    if request.method == 'POST':
        form = ManagerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_manager = True
            user.save()
            return redirect('admin_dashboard')
    else:
        form = ManagerRegistrationForm()
    return render(request, 'user/register_manager.html', {'form': form})

# Manager creates Staff accounts
@login_required
def register_staff(request):
    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_staff_user = True
            user.save()
            return redirect('manager_dashboard')
    else:
        form = StaffRegistrationForm()
    return render(request, 'user/staff_register.html', {'form': form})


@login_required
def edit_user(request, user_id):
    if not request.user.is_admin:
        return redirect('unauthorized')

    # Fetch the user to edit
    user = get_object_or_404(CustomUser, id=user_id)

    # Determine which form to use
    if user.is_manager:
        form_class = ManagerEditForm
    elif user.is_staff_user:
        form_class = StaffEditForm
    else:
        return redirect('admin_dashboard')  # Redirect if neither manager nor staff

    # Handle form submission
    if request.method == 'POST':
        form = form_class(request.POST, instance=user)
        if form.is_valid():
            form.save()
            return redirect('admin_dashboard')  # Redirect after successful edit
    else:
        form = form_class(instance=user)

    return render(request, 'user/edit_user.html', {'form': form, 'user': user})



@login_required
def list_staff(request):
    if not request.user.is_manager:
        return redirect('unauthorized')  # Ensure only managers can access this

    staffs = CustomUser.objects.filter(is_staff_user=True)
    return render(request, 'user/list_staff_to_manager.html', {'staffs': staffs})

@login_required
def edit_staff(request, staff_id):


    staff = get_object_or_404(CustomUser, id=staff_id, is_staff_user=True)

    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST, instance=staff)
        if form.is_valid():
            form.save()
            return redirect('list_staff')
    else:
        form = StaffRegistrationForm(instance=staff)

    return render(request, 'user/edit_staff_by_manager.html', {'form': form, 'staff': staff})


@login_required
def delete_staff(request, staff_id):


    staff = get_object_or_404(CustomUser, id=staff_id, is_staff_user=True)
    staff.delete()
    return redirect('list_staff')







# views.py


def get_dashboard_data(request):
    today = timezone.now().date()

    # Total products (just the count of all products)
    total_products = Product1.objects.count()

    # Low stock products (a queryset)
    low_stock_items = Product1.objects.filter(stock_quantity__lte=F('low_stock_threshold'))
    stockouts = Product1.objects.filter(stock_quantity=0).count()


    # Products nearing expiration (expires within the next 30 days)
    expiration_threshold = today + timedelta(days=30)
    nearing_expiration = Product1.objects.filter(expire_date__gte=today, expire_date__lte=expiration_threshold)

    # Expired products (products whose expiration date has passed)
    expired_products = Product1.objects.filter(expire_date__lt=today)

    # Notifications (list to store alert messages)
    notifications = []

    # Check for expired products
    expired_count = expired_products.count()  # Get the count of expired products
    if expired_count > 0:
        notifications.append(f"{expired_count} product(s) expired today.")

    # Check for nearing expiration products
    nearing_expiration_count = nearing_expiration.count()  # Get the count of nearing expiration products
    if nearing_expiration_count > 0:
        notifications.append(f"{nearing_expiration_count} product(s) nearing expiration today.")

    # Check for low stock items
    low_stock_count = low_stock_items.count()  # Get the count of low stock items
    if low_stock_count > 0:
        notifications.append(f"{low_stock_count} product(s) are low on stock today.")

    # Optionally store the notifications in the database
    for message in notifications:
        if not Notification.objects.filter(message=message).exists():
            Notification.objects.create(message=message)

    notifications=Notification.objects.filter(is_read=False)
    unread_count = notifications.count()
    # Prepare the context for rendering in the template
    context = {
        'total_products': total_products,  # Total count of products
        'low_stock_items': low_stock_count,  # Count of low stock items
        'nearing_expiration': nearing_expiration_count,  # Count of nearing expiration products
        'expired_products': expired_count,  # Count of expired products
        'notifications':notifications,# List of notifications
        'stockouts':stockouts,
        'unread_count':unread_count
    }

    return context



@admin_required
def admin_dashboard(request):
    context = get_dashboard_data(request)
    staff_count = CustomUser.objects.filter(is_staff=True).count()
    manager_count = CustomUser.objects.filter(is_manager=True).count()
    context.update({
        'staff_count': staff_count,
        'manager_count': manager_count
    })
    return render(request, 'admin_dashboard.html', context)

# Manager Dashboard
@manager_required
def manager_dashboard(request):
    context = get_dashboard_data(request)
    return render(request, 'manager_dashboard.html', context)

# Staff Dashboard
@staff_required
def staff_dashboard(request):
    context = get_dashboard_data(request)
    return render(request, 'staff_dashboard.html', context)





#-------------------------------Login,Logout,Change Password,Staff maangement-------------------------------------------------



# def login_view(request):
#     if request.method == 'POST':
#         form = CustomAuthenticationForm(data=request.POST)
#         if form.is_valid():
#             username = form.cleaned_data['username']
#             password = form.cleaned_data['password']
#             user = authenticate(request, username=username, password=password)
#             if user:
#                 login(request, user)
#                 # Redirect based on user roles
#                 if user.is_admin:
#                     return redirect('admin_dashboard')
#                 elif user.is_manager:
#                     return redirect('manager_dashboard')
#                 elif user.is_staff_user:
#                     return redirect('staff_dashboard')
#             else:
#                 # Invalid user error
#                 return render(request, 'user/login.html', {'form': form, 'error': 'Invalid credentials'})
#         else:
#             # Form validation error
#             return render(request, 'user/login.html', {'form': form})
#     else:
#         # GET request: Display login form
#         form = CustomAuthenticationForm()
#     return render(request, 'user/login.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(data=request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user:
                login(request, user)
                messages.success(request, "Login successful!")  # Success message

                # Redirect based on user roles
                if user.is_admin:
                    return redirect('admin_dashboard')
                elif user.is_manager:
                    return redirect('manager_dashboard')
                elif user.is_staff_user:
                    return redirect('staff_dashboard')
            else:
                messages.error(request, "Invalid username or password.")  # Error message
        else:
            messages.error(request, "Invalid form submission. Please try again.")  # Form validation error
    else:
        form = CustomAuthenticationForm()

    return render(request, 'user/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')

def staffManagement(request):
    staffs = CustomUser.objects.filter(is_superuser=False, is_admin=False)

    return render(request,'staff_management.html',{'staffs':staffs})



def staffDisplay(request):
    staffs = CustomUser.objects.filter(is_staff_user = True)

    return render(request,'staff_display.html',{'staffs':staffs})

def managerDisplay(request):
    staffs = CustomUser.objects.filter(is_manager = True)

    return render(request,'manager_display.html',{'staffs':staffs})


def deleteStaff(request,id):
    staff = CustomUser.objects.get(id=id)
    if staff:
        staff.delete()
        messages.warning(request,'removed staff')

    return redirect('staff-management')

def change_password(request, user_id):
    user = get_object_or_404(CustomUser, id=user_id)


    if request.method == 'POST':
        form = ChangepasswordForm(user, request.POST)  # Use your custom form here
        if form.is_valid():
            user.set_password(form.cleaned_data['new_password1'])  # Update the password
            user.save()
            update_session_auth_hash(request, user)  # Keep the user logged in after password change
            messages.success(request, f'Password for {user.username} has been changed successfully.')
            return redirect('admin_dashboard')  # Redirect back to staff management
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = ChangepasswordForm(user)  # Empty form when the page loads

    return render(request, 'user/changepassword.html', {'form': form, 'user': user})


#-------------------------------Category crud-------------------------------------------------


# def category_list(request):
#     categories = Category.objects.all()
#     return render(request, 'categories/category_list.html', {'categories': categories})

import json
from django.utils.safestring import mark_safe

import json
from .models import Category

def category_list(request):
    categories = Category.objects.all()
    for category in categories:
        category.subcat_json = json.dumps([
            {
                'id': sub.id,
                'name': sub.name,
                'description': sub.description
            }
            for sub in category.subcategories.all()
        ])
    return render(request, 'categories/category_list.html', {'categories': categories})

# Add Category
def add_category(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Category added successfully!")
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'categories/category_form.html', {'form': form, 'title': 'Add Category'})

# Edit Category
def edit_category(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Category updated successfully!")
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'categories/category_form.html', {'form': form, 'title': 'Edit Category'})

# Delete Category
def delete_category(request, pk):
    category = get_object_or_404(Category, pk=pk)
    category.delete()
    messages.success(request, "Category deleted successfully!")
    return redirect('category_list')




#-------------------------------products crud-------------------------------------------------


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Product1
from .forms import Product1Form

# Create a Product
def create_product(request):
    if request.method == 'POST':
        form = Product1Form(request.POST, request.FILES)

        if not (request.user.is_admin or request.user.is_manager):
            # Set default value for missing field
            form.data = form.data.copy()
            form.data['low_stock_threshold'] = 10  # or any sensible default

        if form.is_valid():
            form.save()
            messages.success(request, "Product created successfully!")
            return redirect('product')
    else:
        form = Product1Form()
    return render(request, 'products/product_form.html', {'form': form})

# Read Product List
def product_list(request):
    products = Product1.objects.all()
    return render(request, 'products/product_list.html', {'products': products})

# Update a Product
def update_product(request, pk):
    product = get_object_or_404(Product1, pk=pk)
    if request.method == 'POST':
        form = Product1Form(request.POST, request.FILES, instance=product)

        if not (request.user.is_admin or request.user.is_manager):
            # Make the POST data mutable and assign a default value
            form.data = form.data.copy()
            form.data['low_stock_threshold'] = product.low_stock_threshold or 0

        if form.is_valid():
            form.save()
            messages.success(request, "Product updated successfully!")
            return redirect('product')
    else:
        form = Product1Form(instance=product)

    return render(request, 'products/product_form.html', {'form': form})

# Delete a Product
def delete_product(request, pk):
    product = get_object_or_404(Product1, pk=pk)
    product.delete()
    messages.success(request, "Product deleted successfully!")
    return redirect('product')

#-------------------------------Stock Related-------------------------------------------------


def adjust_stock(request, pk):
    product = get_object_or_404(Product1, pk=pk)
    if request.method == 'POST':
        form = StockAdjustmentForm(request.POST)
        if form.is_valid():
            adjustment = form.cleaned_data['adjustment']
            product.stock_quantity += adjustment
            product.save()
            messages.success(request, f"Stock updated successfully! New stock level: {product.stock_quantity}")
            return redirect('product')
    else:
        form = StockAdjustmentForm()
    return render(request, 'products/adjust_stock.html', {'form': form, 'product': product})


# def low_stock_items(request):
#     low_stock_items = Product1.objects.filter(stock_quantity__lte=F('low_stock_threshold'))
#     return render(request, 'products/low_stock_items.html', {'low_stock_items': low_stock_items})



def low_stock_items(request):
    low_stock_items = Product1.objects.filter(stock_quantity__lte=F('low_stock_threshold'))

    if request.method == 'POST' and 'reorder_product' in request.POST:
        product_id = request.POST.get('product_id')
        reorder_quantity = int(request.POST.get('reorder_quantity'))
        product = Product1.objects.get(id=product_id)
        reorder = Reorder.objects.create(
            product=product,
            quantity=reorder_quantity,
            requested_by=request.user,
            supplier_notified=False
        )

        # Send reorder request email
        if product.supplier:
            subject = f'Reorder Request for {product.name}'
            message = (
                f'Dear {product.supplier.name},\n\n'
                f'The product "{product.name}" is running low on stock, and we would like to reorder {reorder_quantity} more units.\n\n'
                f'Current stock level: {product.stock_quantity}\n'
                f'Please let us know if you can fulfill this order.\n\n'
                f'Regards,\nYour Company'
            )
            from_email = settings.DEFAULT_FROM_EMAIL
            to_email = product.supplier.email

            send_mail(subject, message, from_email, [to_email])
            reorder.supplier_notified = True
            reorder.save()

            # Redirect or return a success message
            return HttpResponse('Reorder request sent successfully.')

    return render(request, 'products/low_stock_items.html', {'low_stock_items': low_stock_items})

def reorder_list(request):
    reorders = Reorder.objects.all().select_related('product', 'requested_by')
    return render(request, 'products/reorder_list.html', {'reorders': reorders})


def nearing_expiration_products(request):
    # Products nearing expiration
    today = timezone.now().date()
    expiration_threshold = today + timedelta(days=30)
    nearing_expiration = Product1.objects.filter(expire_date__lte=expiration_threshold, expire_date__gte=today)
    return render(request, 'products/nearing_expiration.html', {'nearing_expiration': nearing_expiration})

def activate_offer(request, product_id):
    if request.method == 'POST':
        # Get product by ID
        product = get_object_or_404(Product1, id=product_id)

        # Get the discount value from the form
        discount_percentage = float(request.POST.get('discount', 0))

        if 0 <= discount_percentage <= 100:
            # Save the discount (convert percentage to decimal for storage)
            product.discount = discount_percentage
            product.save()

        return redirect('nearing_expiration_products')




def expired_products(request):
    # Expired products
    today = timezone.now().date()
    expired_products = Product1.objects.filter(expire_date__lt=today)
    return render(request, 'products/expired_products.html', {'expired_products': expired_products})

def delete_expired_product(request, product_id):

    product = get_object_or_404(Product1, id=product_id)
    product.delete()
    return redirect('expired_products')


def all_notifications(request):
    notifications = Notification.objects.all().order_by('-created_at')
    return render(request, 'products/all_notifications.html', {'notifications': notifications})


#-------------------------------Supplier Related-------------------------------------------------



# views.py


# List all suppliers
def supplier_list(request):
    suppliers = Supplier.objects.all()
    return render(request, 'suppliers/supplier_list.html', {'suppliers': suppliers})

# Add a new suppliers
def supplier_add(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    return render(request, 'suppliers/supplier_form.html', {'form': form})

# View details of a single suppliers
def supplier_view(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    return render(request, 'suppliers/supplier_view.html', {'supplier': supplier})

# Edit an existing suppliers
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            return redirect('supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'suppliers/supplier_form.html', {'form': form})

# Delete a suppliers
def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    supplier.delete()
    return redirect('supplier_list')


#-------------------------------Billing Related-------------------------------------------------




  # Assuming Product1 is the model for products

def finalize_transaction(request):
    if request.method == 'POST':
        # Retrieve cart data from the POST request (it could come from form data or a previous step)
        cart_data = json.loads(request.POST.get('cart_data'))  # Cart data from the QR code scan

        # Process the cart data and reduce product stock
        for item in cart_data:
            product = Product1.objects.get(name=item['product'])  # Get the product by name
            product.stock_quantity -= item['quantity']  # Reduce the stock by the quantity in the cart
            product.save()  # Save the updated product stock

        # Optionally, here you can also create an order record or any other transaction-related logic
        return JsonResponse({'message': 'Transaction completed and stock updated.'})

    return JsonResponse({'error': 'Invalid request method'}, status=400)

def staff_scanner_view(request):
    # You can add logic here to retrieve order data or user details if necessary
    return render(request, 'products/staff_scanner.html')


from django.shortcuts import render
from django.http import JsonResponse
import json

# View to handle QR scan
def scan_customer_qr(request):
    if request.method == "POST":
        # Load the incoming JSON body
        body = json.loads(request.body)
        qr_data = body.get("qr_data")

        # Extract product details from the scanned QR data
        products = qr_data
        total_cost = sum(float(item['price']) * item['quantity'] for item in products)

        # Store the product data and total cost in the session for later use
        request.session['products'] = products
        request.session['total_cost'] = total_cost

        # Send the billing data as a response
        return JsonResponse({
            "message": "Billing data processed successfully",
            "total_cost": total_cost,
            "products": products
        })

# View for the billing page
def billing_page(request):
    # Retrieve the product data and total cost from session
    products = request.session.get('products', [])
    total_cost = request.session.get('total_cost', 0)

    # Render the billing page with the product data and total cost
    return render(request, "products/billing_page.html", {
        "products": products,
        "total_cost": total_cost
    })

#-------------------------------Report  Related-------------------------------------------------

@login_required
def generate_report(request):
    if request.method == 'POST':
        form = ReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.created_by = request.user
            report.save()
            return redirect('view_reports')
    else:
        form = ReportForm()
    return render(request, 'generate_report.html', {'form': form})

@login_required
def view_reports(request):
    reports = Report.objects.filter(created_by=request.user)
    return render(request, 'report_list.html', {'reports': reports})



def report_view_admin(request):

        reports = Report.objects.filter(status='pending')  # Pending reports for review
        return render(request, 'admin_report_list.html', {'reports': reports})

def handle_report_admin(request, report_id):

    report = get_object_or_404(Report, id=report_id)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            report.status = 'approved'
        elif action == 'reject':
            report.status = 'rejected'
        report.save()
        messages.success(request,'successfully updated')
        return redirect('report_admin')


def offer_checker(request):

    return render(request, 'products/offer_scanner.html')

def check_offer(request, product_id):
    try:
        product = Product1.objects.get(id=product_id)
        has_offer = product.discount > 0
        discount_percentage = float(product.discount)
        discounted_price = float(product.price) - (float(product.price) * discount_percentage / 100)

        return JsonResponse({
            "has_offer": has_offer,
            "discount_percentage": discount_percentage if has_offer else 0,
            "discounted_price": discounted_price if has_offer else float(product.price),
        })
    except Product1.DoesNotExist:
        return JsonResponse({"error": "Product not found."}, status=404)
def outofstock(request):
    # Out of stock products
    out_of_stock_items = Product1.objects.filter(stock_quantity=0)
    return render(request, 'products/stockout.html', {'out_of_stock_items': out_of_stock_items})




def mark_notifications_read(request):
    if request.method == "POST":
        Notification.objects.filter(is_read=False).update(is_read=True)
        return JsonResponse({'status': 'success'})





def mark_notification_as_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id)
    notification.is_read = True
    notification.save()

    # Redirect back to the notifications page or wherever you need
    return redirect('all_notifications')
