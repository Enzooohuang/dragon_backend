from django.urls import path
from pdfconverter import views
urlpatterns = [
    path('convert-pdf-to-text/', views.convert_pdf_to_text, name='convert-pdf-to-text'),
]
