# Setup, step by step

Menu names on these websites change sometimes. If you can't find one, send a screenshot (hide all keys).

## 1. Put the code on GitHub
1. On github.com (account sweta017): **New repository** → name `medverify` → **Public** → tick **Add a README** → Create.
2. **Code → Codespaces → Create codespace on main**.
3. Drag `medverify.zip` into the file list on the left.
4. In the Terminal at the bottom, paste:
```
unzip -o medverify.zip && rm medverify.zip
pip install -r requirements.txt
python -m pytest
```
You should see **3 passed**.

## 2. Get the Gemini key
1. Open aistudio.google.com → **Get API key** → Create. Don't add billing.
2. In the terminal, paste this, press Enter, then paste the key (it stays invisible) and press Enter:
```
read -s GEMINI_API_KEY; export GEMINI_API_KEY
```
3. Test:
```
python try_it.py "Vitamin C cures the common cold"
```
4. Save your work:
```
git add . && git commit -m "Add WhatsApp claim checker" && git push
```

## 3. Set up WhatsApp (Meta)
1. Go to developers.facebook.com → log in → **My Apps → Create App** → choose the WhatsApp use case. Create a business portfolio if asked.
2. Open **WhatsApp → API Setup**. Copy the **temporary access token** and **Phone number ID** (not the phone number).
3. Under **To**, add your own WhatsApp number and confirm the code. Send the sample message to check it arrives.
4. **App settings → Basic** → copy the **App secret**.
5. Invent a long random password of letters and numbers. This is your **VERIFY_TOKEN**.

## 4. Put it online (Render)
1. render.com → sign up with GitHub → **New → Web Service** → pick `medverify`.
2. Runtime: Python. Instance type: **Free**.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables: `GEMINI_API_KEY`, `WHATSAPP_TOKEN`, `PHONE_NUMBER_ID`, `APP_SECRET`, `VERIFY_TOKEN`.
6. Deploy. Opening your `https://....onrender.com` address should show "MedVerify is running".

## 5. Connect the two
1. Meta → **WhatsApp → Configuration**.
2. Callback URL: your Render address plus `/webhook`. Verify token: your VERIFY_TOKEN. Click **Verify and save**.
3. Under webhook fields, **Subscribe** to `messages`.
4. From your phone, message the test number: `Garlic lowers blood pressure`.

## 6. Security switches
GitHub → repository **Settings → Code security**: turn on secret scanning, push protection, Dependabot alerts and CodeQL (default setup). Turn on two-factor login on GitHub, Meta, Google and Render.

## If something fails
- **No reply:** check Render → Logs. On the free plan, wait a minute after idle time.
- **Send failed 401:** the temporary token expired (about 24 hours). Copy a new one into Render. For a lasting one, create a System User token in Meta Business settings.
- **"Couldn't check that":** check the Gemini key, or you hit the free limit.
- **A key leaked:** delete it and create a new one immediately.
