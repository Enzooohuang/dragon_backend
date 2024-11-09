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
        message = data.get('message', '')
        editing_block = data.get('editingBlock', {})
        dropped_blocks = data.get('droppedBlocks', [])

        messages = [
            {"role": "system", "content": "You are a helpful assistant that edits and improves text based on given context."}
        ]

        # Structure the content
        prompt = "I need to edit the following text based on the following context and my request:\n\n"

        if message:
            prompt += f"Here is my request, please edit the text based on it: {message} \n\n"

        if editing_block and 'content' in editing_block:
            prompt += f"This is the text I am editing, please edit it based on my request and try to minimize the number of paragraphs and text in the response. If you can edit on the original text in the editing text, do so. If there is no editing text, please create the text based on my request and the contexts: {editing_block['content']}\n\n"

        if dropped_blocks and len(dropped_blocks) > 0:
            prompt += "Here are the contexts that I need to refer to, please use them as the context for editing:\n\n"
            for block in dropped_blocks:
                if block.get('type') == 'image':
                    content = block.get('image')
                    messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "This is the image context that I need to refer to:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": content,
                                        "detail": "auto"
                                    }
                                }
                            ]
                        })
                elif 'content' in block:
                    prompt += f"{block['content']}\n\n"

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
