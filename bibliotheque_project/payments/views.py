from django.http import JsonResponse
from django.conf import settings
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.decorators import login_required
import stripe
from django.shortcuts import render
from cart.models import CartItem

stripe.api_key = settings.STRIPE_SECRET_KEY


def get_cart_items(request):
    cart_items = []
    cart_objects = CartItem.objects.filter(
        user=request.user,
        status=False
    ).select_related('livre')
    
    print(f"DEBUG: User: {request.user}, Is authenticated: {request.user.is_authenticated}")
    print(f"DEBUG: Cart items found: {cart_objects.count()}")

    for cart in cart_objects:
        cart_items.append({
            "titre": cart.livre.titre,
            "unit_price": cart.unit_price,
            "quantity": cart.quantity,
        })

    return cart_items


@require_http_methods(['POST'])
@csrf_protect
def create_checkout_session(request):
    # Vérifier que l'utilisateur est connecté
    if not request.user.is_authenticated:
        return JsonResponse({
            "error": "Vous devez être connecté pour passer une commande"
        }, status=401)
    
    # Vérifier que la clé Stripe est configurée
    if not settings.STRIPE_SECRET_KEY or settings.STRIPE_SECRET_KEY.startswith('sk_test_YOUR'):
        return JsonResponse({
            "error": "Configuration Stripe manquante. Vérifiez votre fichier .env"
        }, status=500)

    cart_items = get_cart_items(request)

    if not cart_items:
        # Vérifier s'il y a des articles pour d'autres statuts (debug)
        all_items = CartItem.objects.filter(user=request.user).count()
        print(f"DEBUG: Total items for user: {all_items}")
        return JsonResponse({
            "error": f"Panier vide (articles trouvés: {all_items})"
        }, status=400)

    line_items = []

    for item in cart_items:
        line_items.append({
            'price_data': {
                'currency': 'eur',
                'product_data': {
                    'name': item['titre'],
                },
                'unit_amount': int(item['unit_price'] * 100),
            },
            'quantity': item['quantity'],
        })

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=line_items,
            mode="payment",
            success_url="http://localhost:8000/payments/success/",
            cancel_url="http://localhost:8000/payments/cancel/",
        )

        return JsonResponse({
            "id": session.id,
            "url": session.url
        })

    except stripe.error.InvalidRequestError as e:
        return JsonResponse({"error": f"Erreur Stripe: {str(e)}"}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"Erreur lors de la création de la session: {str(e)}"}, status=400)


@login_required(login_url='cart:login')
def success(request):
    CartItem.objects.filter(
        user=request.user,
        status=False
    ).update(status=True)

    return render(request, "payments/success.html")


def cancel(request):
    return render(request, "payments/cancel.html")