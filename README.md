# Your booking, your choice: prototype

A clickable prototype of a feature for a home-services app (such as Urban Company) that helps first-time customers book again within 90 days.

**What you can try**
1. Book a service (simulated) and pick a **backup slot**.
2. On the booking day, simulate a late professional or a slot that can't be kept, and choose **what you'd like**.
3. **Happy Check** after the job.
4. **My Home**: build a care plan for your own home and save the reminders to your calendar (.ics).
5. **Something not right?** Get safe checks and a message you can send yourself.

**Safety:** it never books a service, messages Urban Company or a professional, takes any action on an account, or scrapes Urban Company. Bookings, professionals and delays are simulated. Not affiliated with Urban Company.

**Run locally:** `pip install -r requirements.txt && streamlit run app.py`

**AI (optional):** add `MISTRAL_API_KEY` (free Experiment plan at console.mistral.ai) or `GROQ_API_KEY` (free at console.groq.com) in Streamlit Secrets. Mistral is used first if both are set. Without a key, the app uses standard text.
