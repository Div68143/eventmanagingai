# Gather · Campus events

**[Open the live app](https://div68143.github.io/eventmanagingai/)**

## Public edition

The live version uses [web](web/) on GitHub Pages and a [shared data service](service/) with persistent storage. It opens a new workspace automatically. Use **Workspace** to copy the private key for use on another device. Keep it confidential. Use test data only.

Create an item and share its invitation link with another browser or device. Each organizer controls their own records. Use a private window to try the guest flow.

## Local Python edition

The original Python application below runs independently with local accounts and its own database. Local and online data are separate.

Publish events, rank upcoming activities by interest, manage RSVPs and export guest lists.

1. Register, choose **Plan an event**, then enter the venue, future start time, capacity and description. Times use the server's local clock.
2. Open a private browser window and register another account. Search for words used in the event description and RSVP.
3. Return to the organizer view, refresh and download the guest CSV. Only the owner can edit or delete the event and retrieve its roster.

The recommender fits TF-IDF vectors over the current upcoming titles and descriptions and ranks positive cosine matches. It needs overlapping words. The staffing assistant uses transparent rules, one volunteer per 30 registrations and a 10% seating buffer. The venue must still approve capacity.

RSVP writes are serialized with SQLite transactions. The unique event and user pair prevents duplicate registrations.

## Run locally

The working Python edition is in [studio](studio/). The earlier JavaScript prototype remains in the repository for reference. The Python edition is independent and uses Flask and SQLite.

From the project root with Python 3.12 installed, run the following in a virtual environment.

~~~sh
cd studio
python -m pip install -r requirements.txt
python app.py
~~~

Open [localhost](http://127.0.0.1:5011/). Enter a username of 3–32 letters, numbers, periods, underscores or hyphens and a password of at least eight characters, then choose **Create account**. Use **Sign in** on subsequent visits.

Run `python -m unittest -v` inside studio. Tests use temporary databases.

## Data and deployment

The first run creates local.sqlite3 and .session-key in studio. Keep both private. Accounts use hashed passwords and forms use session-bound CSRF tokens. Use the provided development server for local demonstrations. Public deployment would require a production server, HTTPS, rate limiting, backups and managed account recovery.
