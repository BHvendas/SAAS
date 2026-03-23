
import requests

API = "http://127.0.0.1:5000"

key = input("Digite sua key: ")

r = requests.post(API+"/api/login", json={"key":key})

print(r.json())
