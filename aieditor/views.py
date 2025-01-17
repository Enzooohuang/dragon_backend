from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

@csrf_exempt
def get_ai_response(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Only POST requests are allowed"}, status=405)

    try:
        data = json.loads(request.body)
        api_message = data.get('message', '')
        question = api_message.get('message', '')
        editing_blocks = api_message.get('editingBlocks', [])
        source_blocks = api_message.get('sourceBlocks', [])
        print(source_blocks)

        messages = [
            {"role": "system", "content": "You are a helpful assistant that edits and improves text based on given context."}
        ]

        # Structure the content
        prompt = "I need to edit the following text based on the following context and my request:\n\n"

        if question:
            prompt += f"Here is my request, please edit the text based on it: {question} \n\n"

        if editing_blocks and len(editing_blocks) > 0:
            prompt += f"This is the text I am editing, please edit it based on my request and try to minimize the number of paragraphs and text in the response. If you can edit on the original text in the editing text, do so. If there is no editing text, please create the text based on my request. Here is the editing text:\n\n"
            for block in editing_blocks:
                if block.get('type') == 'image':
                    image = block.get('image')
                    print(image)
                    messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "This is the image that I am editing:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image,
                                }
                            }
                        ]
                        })
                else:
                    prompt += f"{block.get('content')}\n\n"

        if source_blocks and len(source_blocks) > 0:
            prompt += "Here are the contexts that I need to refer to, please use them as the context for editing:\n\n"
            for block in source_blocks:
                print(block)
                if block.get('type') == 'image':
                    image = block.get('image')
                    print(image)
                    messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "This is the image context that I need to refer to:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image,
                                }
                            }
                        ]
                        })
                else:
                    prompt += f"{block.get('content')}\n\n"

        prompt += f"Try to use the markdown format to edit the text, h1 is #, h2 is ##, h3 is ###. Try to keep the answer concise and don't breakup into multiple paragraphs and headings if possible. Don't use a lot of bullet points."

        # Add the text prompt first
        messages.append({"role": "user", "content": prompt})

        print(messages)

        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                temperature=0.5,
                max_tokens=2000,
            )

            ai_response = response.choices[0].message.content

            return JsonResponse({
                "ai_response": ai_response,
            })

        except Exception as e:
            print(f"OpenAI API error: {str(e)}")  # For debugging
            return JsonResponse({
                "error": f"OpenAI API error: {str(e)}"
            }, status=500)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON data"}, status=400)


@csrf_exempt
def get_chat_response(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Only POST requests are allowed"}, status=405)

    try:
        data = json.loads(request.body)
        message = data.get('message', '')

        messages = [
            {"role": "system", "content": "You are a helpful assistant that answers questions and provide structured answers."}
        ]

        # Structure the content
        prompt = f"Can you help me with this question: {message}? Please provide a structured answer in markdown format, h1 is #, h2 is ##, h3 is ###. No bold or italic text. Break up the paragraphs using \n\n. Don't need to repeat the question in the answer. Don't add an h1 title to the answer. Try to keep the answer concise and don't breakup into multiple paragraphs if possible. Don't use bullet points."

        # Add the text prompt first
        messages.append({"role": "user", "content": prompt})

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.3,
                max_tokens=1000,
            )

            ai_response = response.choices[0].message.content

            return JsonResponse({
                "ai_response": ai_response,
            })

        except Exception as e:
            print(f"OpenAI API error: {str(e)}")  # For debugging
            return JsonResponse({
                "error": f"OpenAI API error: {str(e)}"
            }, status=500)

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON data"}, status=400)