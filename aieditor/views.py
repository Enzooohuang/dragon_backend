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
        api_message = data.get('message', {})
        question = api_message.get('message', '')
        editing_blocks = api_message.get('editingBlocks', [])
        source_blocks = api_message.get('sourceBlocks', [])


        # Prepare the messages for OpenAI
        messages = [
            {"role": "system", "content": "You are a helpful assistant that edits and improves text based on given context."}
        ]

        # Construct the improved prompt
        prompt = f"""
        You are a highly skilled editor and assistant. Your task is to edit or rewrite the provided text to improve clarity, accuracy, and coherence while aligning with the user's request. Use the context provided to guide your edits, and ensure that the final output is concise, precise, and suitable for replacing the original text seamlessly.

        Here's how you should approach the task:
        1. Refer to the **user's request** to understand the intent behind the edit.
        2. Use the **editing text** as the base for your edits. If possible, directly modify it to address the request and improve its quality.
        3. Use the **context** from the source text as a reference to ensure the edits align with the broader context and intent. Incorporate relevant details when necessary.

        Here is the request: {question}

        ### Text to Edit
        """

        # Add editing blocks first
        for block in editing_blocks:
            if block.get('type') == 'image':
                messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "This is the image that I am editing:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": block.get('image'),
                                }
                            }
                        ]
                        })
            else:
                prompt += f"{block.get('content', '')}\n"

        prompt += "\n### Reference Context\n"

        # Add source blocks separately
        for block in source_blocks:
            if block.get('type') == 'image':
                messages.append({
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "This is the image that I am referring to:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": block.get('image'),
                                }
                            }
                        ]
                        })
            else:
                prompt += f"{block.get('content', '')}\n"

        prompt += """

        ### Guidelines for Your Response, please follow these guidelines strictly:
        - Keep the response concise and focused.
        - If editing text is provided, modify it directly. Minimize introducing new content unless the request explicitly requires it.
        - If no editing text is provided, create a concise draft based on the request and context.
        - Format the response using Markdown (e.g., use `#` for headings, `**` for emphasis, and `-` for bullet points if absolutely necessary).
        - Avoid breaking the response into unnecessary paragraphs or headings unless the request specifies otherwise.
        - Don't repeat the question in the answer
        - Don't use bold or italic text
        - Don't add an h1 title to the answer
        - Use line breaks (\n\n) between paragraphs if needed
        - Avoid bullet points unless absolutely necessary
        - Always ensure the output is well-structured and can replace the original text seamlessly.

        Respond with the final edited version of the text that fulfills the request and aligns with the provided context.
        """

        messages.append({"role": "user", "content": prompt})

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

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def get_chat_response(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Only POST requests are allowed"}, status=405)

    try:
        data = json.loads(request.body)
        api_message = data.get('message', {})
        message = api_message.get('message', '')
        context_blocks = api_message.get('contextBlocks', [])

        messages = [
            {"role": "system", "content": "You are a helpful assistant that provides detailed, comprehensive answers. When appropriate, break down complex topics into clear, well-structured explanations with multiple paragraphs."}
        ]

        # Structure the content
        prompt = f"""
        Please answer this question: {message}

        """

        # Only add context section if there are context blocks
        if context_blocks:
            prompt += "\nHere is the relevant context to help you answer:\n\n### Context Information\n"
            
            # Add context blocks
            for block in context_blocks:
                if block.get('type') == 'image':
                    messages.append({
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "This is the image that I am referring to:"},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": block.get('image'),
                                    }
                                }
                            ]
                            })
                else:
                    prompt += f"{block.get('content', '')}\n"

        prompt += """

        ### Guidelines for Your Response, please follow these guidelines strictly:
        - Provide a comprehensive, detailed answer that thoroughly explains the topic
        - Break down complex information into multiple paragraphs for better readability
        - Format the response in markdown (use # for h1, ## for h2, ### for h3)
        - Use subheadings when appropriate to organize long responses
        - Don't repeat the question in the answer
        - Don't use bold or italic text
        - Don't add an h1 title to the answer
        - Use line breaks between paragraphs
        - Feel free to provide examples, analogies, or additional context when helpful
        - If relevant, explain underlying concepts or principles
        - If the context doesn't contain enough information, provide a detailed answer based on your knowledge
        - Aim to be educational and informative while maintaining clarity

        Please provide your detailed answer now.
        """

        # Add the text prompt first
        messages.append({"role": "user", "content": prompt})

        try:
            response = client.chat.completions.create(
                model="gpt-4o",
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