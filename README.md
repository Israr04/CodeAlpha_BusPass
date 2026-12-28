# CodeAlpha - Cloud-Based Bus Pass System (Task 3)

## What it does
An online bus ticket booking API hosted on the cloud:
- Seat counts and prices are kept on the server, so users cannot change prices.
- Each ticket is signed with HMAC, so forged or edited tickets fail verification (anti-theft).
- Booking uses a database transaction (BEGIN IMMEDIATE), so two people cannot book the last seat at the same time.
- Scalability: gunicorn runs multiple workers, and the cloud platform can add instances as traffic grows.

## Tech stack
Python, Flask, SQLite, HMAC-SHA256, gunicorn, Render (cloud hosting)

## Run locally
    pip install -r requirements.txt
    python app.py

## API
- GET /routes : list routes, prices and seats left
- POST /book : JSON {"route_id": "R1", "passenger": "Ravi"} returns a ticket
- GET /verify/TICKET : checks whether a ticket is genuine

## Future improvement
For production, replace SQLite with a hosted PostgreSQL database.

## Live link
https://codealpha-buspass-krw7.onrender.com

## Author
Mohammed Israr M, CodeAlpha internship
