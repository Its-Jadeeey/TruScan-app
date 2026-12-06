import sys
import firebase_admin
from firebase_admin import credentials, auth

firebase_admin.initialize_app(credentials.Certificate("serviceAccountKey.json"))
user = auth.get_user_by_email(sys.argv[1])
auth.set_custom_user_claims(user.uid, {"admin": True})
print("Admin claim set for", user.email)