from django.http import HttpResponse, FileResponse
from django.shortcuts import render, redirect
from django.conf import settings
from sklearn.linear_model import QuantileRegressor
import numpy as np
import json
import os
from .models import Prediction, Wastage, Product
import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
import base64
from PIL import Image


# Sample data for demonstration (replace with actual data in production)
X = np.array([[10], [20], [30], [40], [50]])  # Example raw material input data
y = np.array([9, 18, 27, 36, 45])  # Example yield output data

# Quantile Regression Model Training
model = QuantileRegressor(quantile=0.5).fit(X, y)

# Path to your JSON file
JSON_FILE_PATH = os.path.join(settings.BASE_DIR, 'predictions', 'data', 'products.json')

def load_products_from_json():
    try:
        with open(JSON_FILE_PATH, 'r') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Error: products.json not found.")
        return []
    except json.JSONDecodeError:
        print(f"Error: Failed to parse products.json.")
        return []

def home(request):
    """Handles the home page where users input the raw material."""
    if request.method == 'POST':
        raw_material = request.POST.get('raw_material')
        if not raw_material:
            return render(request, 'error.html', {'message': 'Please provide raw material input.'})
        return redirect('predict', raw_material=raw_material)
    return render(request, 'home.html')

def predict(request, raw_material):
    try:
        raw_material = float(raw_material)
    except ValueError:
        return render(request, 'error.html', {'message': 'Invalid raw material value.'})

    # Prediction logic
    predicted_yield = model.predict([[raw_material]])[0]
    predicted_wastage = raw_material - predicted_yield
    predicted_recycle = predicted_wastage * 0.5

    # Save the prediction to the database
    prediction = Prediction(
        raw_material=raw_material,
        predicted_yield=predicted_yield,
        predicted_wastage=predicted_wastage,
        predicted_recycle=predicted_recycle
    )
    prediction.save()

    # Load product data from the JSON
    product_data = load_products_from_json()

    # Find the corresponding wastage breakdown based on the yield value
    wastage_breakdown = []
    for item in product_data:
        if item['min_yield'] <= predicted_yield <= item['max_yield']:
            for waste in item.get('wastage', []):
                wastage_amount = (waste['percentage'] / 100) * predicted_wastage
                wastage_breakdown.append({
                    'name': waste['name'],
                    'amount': wastage_amount
                })
                # Save the wastage to the database
                Wastage.objects.create(
                    prediction=prediction,
                    name=waste['name'],
                    amount=wastage_amount
                )
            # Save products related to the prediction
            for product_info in item.get('products', []):
                Product.objects.create(
                    prediction=prediction,
                    name=product_info['name'],
                    description=product_info.get('use', '')
                )
            break  # Stop once the correct range is found

    context = {
        'raw_material': raw_material,
        'predicted_yield': predicted_yield,
        'predicted_wastage': predicted_wastage,
        'predicted_recycle': predicted_recycle,
        'wastage_breakdown': wastage_breakdown  # Pass the detailed wastage breakdown
    }

    return render(request, 'predict.html', context)

def products_view(request, yield_value):
    """Displays products that can be made based on the yield value."""
    try:
        yield_value = float(yield_value)
    except ValueError:
        return HttpResponse("Invalid yield value", status=400)

    # Load the product data from the JSON file
    product_data = load_products_from_json()

    # Find products that match the given yield value
    available_products = []
    for item in product_data:
        if item['min_yield'] <= yield_value <= item['max_yield']:
            available_products = item.get('products', [])
            break  # Exit the loop once the matching range is found

    context = {
        'yield_value': yield_value,
        'products': available_products  # Pass products (with description or details) to the template
    }

    return render(request, 'products.html', context)

def wastage_view(request, yield_value):
    try:
        yield_value = float(yield_value)
    except ValueError:
        return HttpResponse("Invalid yield value", status=400)

    # Assume raw_material is stored in a session or passed as a parameter
    raw_material = request.session.get('raw_material')  # Retrieve from session
    if not raw_material:
        raw_material = request.GET.get('raw_material')  # Or retrieve via query parameter

    # Wastage breakdown logic
    product_data = load_products_from_json()
    total_predicted_wastage = yield_value * 0.2

    wastage_breakdown = []
    for item in product_data:
        if item['min_yield'] <= yield_value <= item['max_yield']:
            for waste in item.get('wastage', []):
                wastage_breakdown.append({
                    'name': waste['name'],
                    'amount': (waste['percentage'] / 100) * total_predicted_wastage,
                    'percentage': waste['percentage'],
                    'toxic_action': waste.get('toxic_action', 'N/A'),
                    'effect': waste.get('effect', 'N/A')
                })
            break

    context = {
        'yield_value': yield_value,
        'total_predicted_wastage': total_predicted_wastage,
        'wastage_breakdown': wastage_breakdown,
        'raw_material': raw_material,  # Make sure raw_material is passed here
    }

    return render(request, 'wastage.html', context)



def create_pie_chart(raw_material, predicted_yield, predicted_wastage, predicted_recycle):
    labels = ['Raw Material Input', 'Predicted Yield', 'Predicted Wastage', 'Predicted Recycle']
    sizes = [raw_material, predicted_yield, predicted_wastage, predicted_recycle]
    colors = ['#66b3ff', '#99ff99', '#ff9999', '#ffcc99']
    
    # Explode the pie chart slightly to separate wedges
    explode = (0.05, 0.05, 0.05, 0.05)
    
    # Increase width by setting the figure size wider (e.g., 7x5)
    plt.figure(figsize=(7, 5))  # Wider chart
    plt.pie(
        sizes, 
        labels=labels, 
        autopct='%1.1f%%', 
        startangle=90, 
        colors=colors, 
        explode=explode,  # Exploding the wedges for clarity
        textprops={'fontsize': 12}  # Larger font size for better readability
    )
    plt.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle

    # Save to a buffer as a PNG
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight')  # Make sure the chart is tightly packed
    buffer.seek(0)
    plt.close()
    
    return buffer


# Function to find product and wastage data based on predicted yield
def get_product_and_wastage(predicted_yield):
    product_data = load_products_from_json()
    for item in product_data:
        if item['min_yield'] <= predicted_yield <= item['max_yield']:
            return item['products'], item['wastage']
    return [], []  # Return empty if no match

# Main PDF generation function with improved layout
IMAGE_DIR = 'aluminum_predictor\predictions\static\image'

def generate_pdf(request, raw_material, predicted_yield, predicted_wastage, predicted_recycle):
    raw_material_float = float(raw_material)
    predicted_yield_float = float(predicted_yield)
    predicted_wastage_float = float(predicted_wastage)
    predicted_recycle_float = float(predicted_recycle)

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    # Define fonts and colors
    title_font = "Helvetica-Bold"
    header_font = "Helvetica"
    content_font = "Times-Roman"
    header_color = colors.HexColor("#4F81BD")
    body_color = colors.HexColor("#333333")

    # Title and main section
    c.setFont(title_font, 18)
    c.setFillColor(header_color)
    c.drawString(150, 750, "Aluminum Prediction Report")

    y_position = 700
    c.setFont(header_font, 14)
    c.setFillColor(body_color)
    c.drawString(50, y_position, "Input Data and Predictions")

    y_position -= 40
    c.setFont(content_font, 12)
    c.setFillColor(body_color)
    c.drawString(60, y_position, f"Raw Material Input: {raw_material_float:.1f} Kg")
    y_position -= 20
    c.drawString(60, y_position, f"Predicted Aluminum Yield: {predicted_yield_float:.1f} Kg")
    y_position -= 20
    c.drawString(60, y_position, f"Total Predicted Wastage: {predicted_wastage_float:.1f} Kg")
    y_position -= 20
    c.drawString(60, y_position, f"Predicted Recycle: {predicted_recycle_float:.1f} Kg")

    # Add extra spacing before pie chart
    y_position -= 50

    # Generate the pie chart and insert it into the PDF
    pie_chart = create_pie_chart(raw_material_float, predicted_yield_float, predicted_wastage_float, predicted_recycle_float)
    pie_chart_image = ImageReader(pie_chart)
    c.drawImage(pie_chart_image, 50, y_position - 250, width=350, height=250)
    y_position -= 280

    # Fetch product and wastage breakdown based on predicted yield
    products, wastage_breakdown = get_product_and_wastage(predicted_yield_float)

    # Product section (without image handling)
    y_position -= 20
    c.setFont(header_font, 14)
    c.setFillColor(header_color)
    c.drawString(50, y_position, "Available Products Based on Yield:")

    y_position -= 40
    c.setFont(content_font, 12)
    c.setFillColor(body_color)

    # Include product information (without images)
    for product in products:
        product_name = product['name']
        product_use = product.get('use', 'No Description')

        # Draw product name and use description (skip image part)
        c.drawString(60, y_position, f"- {product_name}: {product_use}")
        y_position -= 20

    # Wastage breakdown section
    y_position -= 20
    c.setFont(header_font, 14)
    c.setFillColor(header_color)
    c.drawString(50, y_position, "Wastage Breakdown:")

    y_position -= 40
    c.setFont(content_font, 12)
    c.setFillColor(body_color)
    for waste in wastage_breakdown:
        c.drawString(60, y_position, f"- {waste['name']}: {waste['percentage']}%")
        y_position -= 20
        c.drawString(80, y_position, f"   Toxic Action: {waste['toxic_action']}")
        y_position -= 20
        c.drawString(80, y_position, f"   Effect: {waste['effect']}")
        y_position -= 40

    # Finalize PDF
    c.save()

    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename="prediction_report.pdf")


def predict_again(request):
    """Redirects the user to the home page to make another prediction."""
    return redirect('home')
