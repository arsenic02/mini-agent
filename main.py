# import os
# import time
# from dotenv import load_dotenv
# from google import genai
# from google.genai import errors, types
#
# load_dotenv()
#
# CANDIDATES = [
#     "gemini-3.5-flash",
#     "gemini-3.5-flash-lite",
#     "gemini-3.1-flash-lite",
#     "gemini-3.7-flash",
#     "gemini-3.6-flash",
#     "gemini-3.8-flash",
#     "gemini-2.5-flash-lite",
# ]
#
# client = genai.Client(
#     api_key=os.environ["GEMINI_API_KEY"],
#     http_options=types.HttpOptions(timeout=20000),  # 20 s po pokušaju
# )
#
#
# def find_working_model(prompt="Reci zdravo u jednoj rečenici."):
#     for model in CANDIDATES:
#         try:
#             print(f"Probam {model} ...")
#             response = client.models.generate_content(model=model, contents=prompt)
#             print(f"OK: {model}")
#             return model, response.text
#         except errors.APIError as e:
#             print(f"  -> {e.code} {e.status}, idem dalje")
#         except Exception as e:  # tajmaut, mreža...
#             print(f"  -> {type(e).__name__}, idem dalje")
#         time.sleep(1)
#     return None, None
#
#
# model, text = find_working_model()
# if model:
#     print(f"\nRadi: {model}\nOdgovor: {text}")
# else:
#     print("Nijedan model trenutno ne odgovara, probaj kasnije.")
#
#
#
# # import os
# # from dotenv import load_dotenv
# # from google import genai
# #
# # load_dotenv()
# # client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
# #
# # # for m in client.models.list():
# # #     print(m.name)
# #
# # response = client.models.generate_content(
# #     model="gemini-3.5-flash",
# #     contents="Reci zdravo u jednoj rečenici.",
# # )
# # print(response.text)