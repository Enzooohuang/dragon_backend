from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from marker.convert import convert_single_pdf
from marker.models import load_all_models
import json
import base64
from io import BytesIO
import requests
import os
import time
from json import dumps


def convert_pil_to_base64(pil_image):
    # Create a BytesIO object
    buffered = BytesIO()
    # Save the image as PNG to the BytesIO object
    pil_image.save(buffered, format="PNG")
    # Get the byte value from the BytesIO object and encode it to base64
    img_str = base64.b64encode(buffered.getvalue()).decode()
    # Return the base64 string with data URI prefix
    return f"data:image/png;base64,{img_str}"

@csrf_exempt
def convert_pdf_to_text(request):
    if request.method == 'POST':
        try:
            # Handle form-data
            pdf_file = request.FILES.get('pdfFile')
            if not pdf_file:
                # If not in FILES, try to get from body
                pdf_file = request.body
                
            if not pdf_file:
                return JsonResponse({"error": "No PDF file provided"}, status=400)
            
            model_lst = load_all_models()
            full_text, images, out_meta = convert_single_pdf(pdf_file, model_lst)

            # Convert images dictionary to base64
            base64_images = {
                image_name: convert_pil_to_base64(pil_image) 
                for image_name, pil_image in images.items()
            }
            print(full_text)

            return JsonResponse({
                "text": full_text,
                "images": base64_images,
                "metadata": out_meta
            })

        except Exception as e:
            print(f"Error processing PDF: {str(e)}")
            return JsonResponse({"error": f"Error processing PDF: {str(e)}"}, status=500)

    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def convert_pdf_to_md(request):
    if request.method == 'POST':
        try:
            filename = request.POST.get('filename')
            pdf_file = request.FILES.get('pdfFile')
            if not pdf_file:
                # If not in FILES, try to get from body
                pdf_file = request.body
                
            if not pdf_file:
                return JsonResponse({"error": "No PDF file provided"}, status=400)
            
            print(filename)
            url = "https://www.datalab.to/api/v1/marker"

            form_data = {
                'file': (filename, pdf_file, 'application/pdf'),
                'langs': (None, "English"),
                "force_ocr": (None, False),
                "paginate": (None, False),
                'output_format': (None, 'markdown'),
                "use_llm": (None, False),
                "strip_existing_ocr": (None, False),
                "disable_image_extraction": (None, False)
            }

            headers = {"X-Api-Key": os.getenv("MARKER_API_KEY")}

            response = requests.post(url, files=form_data, headers=headers)
            data = response.json()
            print(data)


            max_polls = 300
            check_url = data["request_check_url"]

            for i in range(max_polls):
                time.sleep(2)
                response = requests.get(check_url, headers=headers) # Don't forget to send the auth headers
                data = response.json()

                if data["status"] == "complete":
                    break

            if data["status"] != "complete":
                return JsonResponse({"error": "Conversion timed out"}, status=500)
            
            base64_images = {
                image_name: f"data:image/png;base64,{value}"
                for image_name, value in data["images"].items()
            }
            
            return JsonResponse({
                "text": data["markdown"],
                "images": base64_images,
            })
        except Exception as e:
            print(f"Error processing PDF: {str(e)}")
            return JsonResponse({"error": f"Error processing PDF: {str(e)}"}, status=500)

    return JsonResponse({"error": "Method not allowed"}, status=405)