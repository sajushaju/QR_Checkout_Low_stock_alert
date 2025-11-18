from django.db.models import Sum
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render
from .models import Product1, CartItem, CheckoutQR
import json
import qrcode
from io import BytesIO

from django.core.files import File
from django.shortcuts import get_object_or_404, render
# def scanner_view(request):
#     # You can add logic here to retrieve order data or user details if necessary
#     return render(request, 'store/checkout.html')  # Render the checkout temp

def scanner_view(request):
    if request.method == 'POST':
        # Handle data sent from the frontend (via AJAX)
        try:
            data = request.POST
            product = data.get('product')
            quantity = int(data.get('quantity'))
            price = float(data.get('price'))

            # Create and save the CartItem to the database
            cart_item = CartItem.objects.create(
                product=product,
                quantity=quantity,
                price=price
            )
            cart_item.save()

            return JsonResponse({'status': 'success', 'message': 'Item added to cart'})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})

    return render(request, 'store/checkout.html')


def product_list(request):
    products = Product1.objects.all()
    return render(request, 'store/product_list.html', {'products': products})

def add_to_cart(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product_id = data.get('product_id')
            quantity = int(data.get('quantity', 1))
            product = Product1.objects.get(id=product_id)
            if product.stock_quantity >= quantity:
                cart_item, created = CartItem.objects.get_or_create(product=product)
                cart_item.quantity += quantity
                cart_item.save()
                return JsonResponse({'success': True, 'message': f'{quantity} {product.name}(s) added to cart.'})
            else:
                return JsonResponse({'success': False, 'message': 'Not enough stock available.'})

        except Product1.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Product not found.'})
    return JsonResponse({'success': False, 'message': 'Invalid request.'})


def generate_checkout_qr(request):
    try:
        # Get cart items
        cart_items = CartItem.objects.all()

        # Check if the cart is empty
        if not cart_items.exists():
            return JsonResponse({'error': 'Cart is empty. Please add products to the cart before generating a QR code.'}, status=400)

        # Prepare cart data for QR code
        cart_data = [
            {
                'products': item.product.name,  # Assuming `products` points to `Product1`
                'quantity': item.quantity,
                'price': str(item.product.price),  # Assuming `price` exists in `Product1`
            }
            for item in cart_items
        ]

        # Generate QR Code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(json.dumps(cart_data))  # Serialize cart_data to JSON string
        qr.make(fit=True)
        img = qr.make_image(fill='black', back_color='white')

        # Save Checkout QR Code
        buffer = BytesIO()
        img.save(buffer)
        buffer.seek(0)

        # Create CheckoutQR object and save the image
        checkout_qr = CheckoutQR.objects.create(cart_data=cart_data)
        checkout_qr.qr_code.save('checkout_qr.png', File(buffer), save=True)

        # Update products stock after checkout
        for item in cart_items:
            product = item.product
            product.stock_quantity -= item.quantity  # Reduce the stock based on the quantity purchased
            product.save()  # Save the updated stock

        # Clear the cart after QR code is generated
        cart_items.delete()

        # Return the URL of the generated QR code
        return JsonResponse({'message': 'Checkout QR Code generated, cart cleared, and stock updated!', 'qr_url': checkout_qr.qr_code.url})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)



# def scan_checkout_qr(request):
#     # Simulate scanning the QR code and decoding it
#     # Replace with actual scanning logic as needed
#     checkout_qr = CheckoutQR.objects.latest('created_at')  # Assuming the latest QR code is used
#     cart_data = checkout_qr.cart_data
#     print(cart_data)
#
#     # Calculate total cost
#     total_cost = sum(float(item['price']) * item['quantity'] for item in cart_data)
#
#     return render(request, 'store/billing.html', {'cart_data': cart_data, 'total_cost': total_cost})



def scan_checkout_qr(request):
    checkout_qr = CheckoutQR.objects.latest('created_at')
    cart_data = checkout_qr.cart_data

    updated_cart = []
    subtotal = 0

    for item in cart_data:
        try:
            product = Product1.objects.get(name=item['products'])
            discounted_price = float(product.discounted_price)
            item_total = discounted_price * item['quantity']
            subtotal += item_total

            updated_cart.append({
                'product': product.name,
                'quantity': item['quantity'],
                'original_price': float(product.price),
                'discount': float(product.discount),
                'discounted_price': round(discounted_price, 2),
                'total_price': round(item_total, 2),
            })
        except Product1.DoesNotExist:
            continue

    gst_percent = 18
    gst_amount = round((subtotal * gst_percent) / 100, 2)
    grand_total = round(subtotal + gst_amount, 2)

    context = {
        'cart_data': updated_cart,
        'subtotal': round(subtotal, 2),
        'gst_percent': gst_percent,
        'gst_amount': gst_amount,
        'total_cost': grand_total,
        'checkout_qr':checkout_qr,
    }
    return render(request, 'store/billing.html', context)

from django.conf import settings

def product_detail(request, product_id):
    product = get_object_or_404(Product1, id=product_id)
    return JsonResponse({
        'id': product.id,
        'name': product.name,
        'price': str(product.price),
        'stock_quantity': product.stock_quantity,
        'qr_code': product.qr_code.url,
    })



#------------------------------------cart view,update,add----------------------------------

def cart_review_page(request):
    # This view renders the cart review page HTML template
    return render(request, 'store/cart_review.html')


def review_cart(request):
    if request.method == 'GET':
        # Fetch all items in the cart for the logged-in user or globally
        cart_items = CartItem.objects.all()  # You might want to filter this by user

        # Calculate total cost
        total_cost = sum(item.quantity * item.product.price for item in cart_items)

        # Prepare cart data in the format expected by the frontend
        cart_data = [
            {
                'cart_item_id': item.id,
                'product_id': item.product.id,
                'product_name': item.product.name,
                'quantity': item.quantity,
                'price': item.product.price,
                'total_price': item.quantity * item.product.price,
            }
            for item in cart_items
        ]

        # Return the data as JSON
        return JsonResponse({
            'success': True,
            'cart': cart_data,
            'total_cost': total_cost,
        })

    # Handle invalid requests (non-GET)
    return JsonResponse({'success': False, 'message': 'Invalid request.'})


def update_quantity(request):
    if request.method == 'POST':
        try:
            # Parse request data
            data = json.loads(request.body)
            cart_item_id = data.get('cart_item_id')
            quantity = int(data.get('quantity'))

            # Fetch the cart item
            cart_item = CartItem.objects.get(id=cart_item_id)

            if quantity > 0:
                # Update quantity if greater than zero
                if quantity <= cart_item.product.stock_quantity:
                    cart_item.quantity = quantity
                    cart_item.save()
                    return JsonResponse({'success': True, 'message': 'Cart updated successfully.'})
                else:
                    return JsonResponse({'success': False, 'message': 'Quantity exceeds available stock.'})
            else:
                # Remove the cart item if quantity is zero
                cart_item.delete()
                return JsonResponse({'success': True, 'message': 'Item removed from the cart.'})

        except CartItem.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Cart item not found.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Invalid request.'})


def delete_cart_item(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            cart_item_id = data.get('cart_item_id')

            # Fetch the cart item
            cart_item = CartItem.objects.get(id=cart_item_id)

            # Delete the cart item
            cart_item.delete()

            return JsonResponse({'success': True, 'message': 'Item removed from the cart.'})
        except CartItem.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Cart item not found.'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Invalid request.'})




def cart_item_count_ajax(request):
    total_items = CartItem.objects.aggregate(total_quantity=Sum('quantity'))['total_quantity'] or 0
    return JsonResponse({'total_items': total_items})
