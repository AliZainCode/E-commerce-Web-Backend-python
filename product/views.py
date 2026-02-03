from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db.models import Avg

from .filters import ProductsFilter
from .serializers import ProductSerializer, ProductImagesSerializer
from .models import Product, ProductImages, Review


# -------------------------------
# GET: List all products with pagination & filters
# -------------------------------
@api_view(['GET'])
def get_products(request):
    filterset = ProductsFilter(request.GET, queryset=Product.objects.all().order_by('id'))
    count = filterset.qs.count()

    # Pagination
    resPerPage = 5
    paginator = PageNumberPagination()
    paginator.page_size = resPerPage
    queryset = paginator.paginate_queryset(filterset.qs, request)

    serializer = ProductSerializer(queryset, many=True)

    return Response({
        "count": count,
        "resPerPage": resPerPage,
        "products": serializer.data
    })


# -------------------------------
# GET: Single product details
# -------------------------------
@api_view(['GET'])
def get_product(request, pk):
    product = get_object_or_404(Product, id=pk)
    serializer = ProductSerializer(product, many=False)
    return Response({"product": serializer.data})


# -------------------------------
# POST: Create new product
# -------------------------------
@api_view(['POST'])
def new_product(request):
    serializer = ProductSerializer(data=request.data)

    if serializer.is_valid():
        product = serializer.save()
        return Response({"product": ProductSerializer(product).data}, status=status.HTTP_201_CREATED)
    else:
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# -------------------------------
# POST: Upload product images
# -------------------------------
@api_view(['POST'])
def upload_product_images(request):
    data = request.data
    files = request.FILES.getlist('images')

    # Ensure product exists
    product = get_object_or_404(Product, id=data.get('product'))

    images = []
    for f in files:
        image = ProductImages.objects.create(product=product, image=f)
        images.append(image)

    serializer = ProductImagesSerializer(images, many=True)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


# -------------------------------
# PUT: Update product
# -------------------------------
@api_view(['PUT'])
def update_product(request, pk):
    product = get_object_or_404(Product, id=pk)
    data = request.data

    product.name = data.get('name', product.name)
    product.description = data.get('description', product.description)
    product.price = data.get('price', product.price)
    product.category = data.get('category', product.category)
    product.brand = data.get('brand', product.brand)
    product.ratings = data.get('ratings', product.ratings)
    product.stock = data.get('stock', product.stock)

    product.save()
    serializer = ProductSerializer(product, many=False)
    return Response({"product": serializer.data}, status=status.HTTP_200_OK)


# -------------------------------
# DELETE: Delete product and its images
# -------------------------------
@api_view(['DELETE'])
def delete_product(request, pk):
    product = get_object_or_404(Product, id=pk)

    # Delete related images
    images = ProductImages.objects.filter(product=product)
    for img in images:
        img.delete()

    product.delete()
    return Response({'detail': 'Product deleted successfully'}, status=status.HTTP_200_OK)


#  -------------------------------
# POST: Add or update product review
# -------------------------------
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_review(request, pk):
    user = request.user
    product = get_object_or_404(Product, id=pk)
    data = request.data

    rating_value = int(data.get('rating', 0))
    comment = data.get('comment', '')

    # Validate rating
    if rating_value <= 0 or rating_value > 5:
        return Response({'detail': 'Rating must be between 1 and 5'}, status=status.HTTP_400_BAD_REQUEST)

    # Check if review already exists
    existing_review = Review.objects.filter(user=user, product=product)

    if existing_review.exists():
        # Update existing review
        review = existing_review.first()
        review.rating = rating_value
        review.comment = comment
        review.save()
        message = 'Review updated successfully'
    else:
        # Create new review
        Review.objects.create(
            user=user, 
            product=product, 
            rating=rating_value, 
            comment=comment
            )
        message = 'Review added successfully'

    # Update product average rating
    avg_data = product.reviews.aggregate(avg_ratings=Avg('rating'))
    avg_rating = avg_data['avg_ratings'] or 0
    product.ratings = avg_rating
    product.save()

    return Response({'detail': message, 'average_rating': avg_rating}, status=status.HTTP_200_OK)


# -------------------------------
# DELETE: Delete product review
# -------------------------------
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_review(request, pk):
    user = request.user
    product = get_object_or_404(Product, id=pk)

    review = product.reviews.filter(user=user)

    if review.exists():
        review.delete()

        # Update product average rating
        avg_data = product.reviews.aggregate(avg_ratings=Avg('rating'))
        avg_rating = avg_data['avg_ratings'] or 0
        product.ratings = avg_rating
        product.save()

        return Response({'detail': 'Review deleted successfully', 'average_rating': avg_rating}, status=status.HTTP_200_OK)
    else:
        return Response({'detail': 'Review does not exist'}, status=status.HTTP_404_NOT_FOUND)
