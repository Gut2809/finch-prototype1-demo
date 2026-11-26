# Deploying and removing the FINCH Prototype 1 demo

Contains NO secrets. The password lives only in Streamlit's hosted Secrets box.

## A. Make the password hash (on your Windows laptop; nothing is sent anywhere)
    cd C:\Users\Gut\FINCH_Prototype1_Demo
    C:\Users\Gut\Finch\.venv\Scripts\python.exe tools\make_password_hash.py
Type the password twice (hidden). Copy the single `password_hash = "..."` line it prints. Keep the password in your password manager.

## B. Put the demo on GitHub (only this folder, never the main Finch project)
1. github.com -> New repository -> name `finch-prototype1-demo` -> **Private is fine** (Streamlit can read private repos) -> do NOT add a README.
2. In PowerShell:

       cd C:\Users\Gut\FINCH_Prototype1_Demo
       git remote add origin https://github.com/<your-username>/finch-prototype1-demo.git
       git push -u origin main --tags

   A browser window may ask you to sign in to GitHub.

## C. Streamlit Community Cloud
1. share.streamlit.io -> sign in with GitHub -> Create app -> "Deploy a public app from GitHub" (also works for a private repo after you grant access).
2. Repository `finch-prototype1-demo`, branch `main`, **Main file path `app/finch_app.py`**.
3. Open **Advanced settings -> Secrets** and paste the `password_hash = "..."` line from step A. Choose Python 3.12 or 3.13. Deploy.
4. Settings -> Sharing: if the app is public, anyone with the link reaches the *password screen*; the dashboard needs the password.
   (Do not list it anywhere public.) The link looks like `https://<name>.streamlit.app`.

## D. Check it (about 3 minutes)
- Open the link in a private/incognito window: you must see only the red/cream login card, no sidebar, no dashboard text.
- Wrong password -> "Incorrect password." Correct password -> Overview. Click all five sidebar pages. Click Log out -> login card again.
- Reload the page after login: still logged in for that tab; open the link in a second private window: asks for the password again.

## E. Before presenting on the Mac (checklist)
1. Open the link in Safari **and** Chrome the evening before; log in; visit all five pages; open one Needs Review item and press "Show the video evidence".
2. Streamlit apps on the free tier go to sleep after about a day without visitors: open the link a few minutes before you present
   (if you see "Zzzz - this app has gone to sleep", press the wake-up button and wait ~1 minute).
3. Save the password in your password manager; type it, do not put it on a slide.
4. Fallback if venue Wi-Fi fails: use a phone hotspot; otherwise play the screen recording (record the five pages now, 2-3 minutes, with QuickTime on the Mac
   or Windows Game Bar) and keep screenshots in your slides. Keep the recording on the Mac itself.

## F. Take it offline after 2 December (nothing here deletes your local work)
1. Streamlit Cloud dashboard -> the app's menu (three dots) -> **Delete app**. The link stops working at once. (Or: Settings -> Sharing -> restrict viewing to invited emails.)
2. Revoke the password: the secret disappears with the app. If you keep the app, edit Secrets and replace the hash.
3. GitHub: repository Settings -> Danger Zone -> Make private (or Delete). Optional.
4. Check: open the old link in a private window; it should show "not found" or ask you to sign in.
5. Redeploy later: repeat steps C-D (the repo and the local folder `C:\Users\Gut\FINCH_Prototype1_Demo` stay as they are).
Deleting the app does not touch: this folder, the git tag `prototype-1` and `demo-open-v1`, the main project `C:\Users\Gut\Finch`, or your human labels.

## Security limits of a shared password (be honest in Q&A)
- Everyone shares one password; there is no per-person log, and you cannot tell who used it. Change the secret to revoke everyone.
- A password screen is not a private network. Anyone with the link can *try* passwords; we add a 1-second delay, a per-visitor lockout after 5 misses
  and a short global lockout after 30 misses in 10 minutes, but a long random password is still the real protection.
- Streamlit is hosted by a third party; the data is synthetic precisely so that nothing sensitive is exposed even if the password leaks.
- The login code protects the page content; it is not a certified security product.
