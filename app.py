import time
import pandas as pd
import requests
import streamlit as st

# The same steam_games.csv that is in this repository
games = pd.read_csv("steam_games.csv")

st.title("Dorm Room Deals")
st.write("Find a well-reviewed Steam game that fits your genre, budget, and laptop, then see which ones are on sale today and which are hidden gems.")

# The student's three choices (Cell 1 in the notebook), now picked on the page
GENRE = st.selectbox("Genre", ["Indie", "Action", "Adventure", "RPG", "Simulation", "Strategy", "Casual", "Sports", "Racing"])
MAX_PRICE = st.slider("Price limit in dollars", 0, 70, 20)
SYSTEM = st.selectbox("Your laptop", ["windows", "mac", "linux"])


# ---------- The same functions as the notebook ----------

def has_genre(genres):
    return GENRE in str(genres)

def find_fits(games, max_price, system):
    fits = games[games["pct_pos_total"] >= 85]
    fits = fits[fits["genres"].apply(has_genre)]
    fits = fits[fits["price"] <= max_price]
    fits = fits[fits[system] == True]
    return fits

URL = "https://www.cheapshark.com/api/1.0/games"
HEADERS = {"User-Agent": "MIST4600-dorm-room-deals"}

def get_today(appid):
    time.sleep(1)
    response = requests.get(URL, params={"steamAppID": appid}, headers=HEADERS)
    if response.status_code != 200:
        return 0
    data = response.json()
    if len(data) == 0:
        return 0
    return float(data[0]["cheapest"])

def get_lowest_ever(appid):
    time.sleep(1)
    response = requests.get(URL, params={"steamAppID": appid}, headers=HEADERS)
    if response.status_code != 200:
        return 0
    data = response.json()
    if len(data) == 0:
        return 0
    game_id = data[0]["gameID"]
    response2 = requests.get(URL, params={"id": game_id}, headers=HEADERS)
    if response2.status_code != 200:
        return 0
    data2 = response2.json()
    return float(data2["cheapestPriceEver"]["price"])

class DealPick:
    def __init__(self, name, regular_price, today_price, lowest_price):
        self.name = name
        self.regular_price = regular_price
        self.today_price = today_price
        self.lowest_price = lowest_price

    def on_sale(self):
        return self.today_price < self.regular_price

    def card(self):
        return f"{self.name}: ${self.today_price} today, regular ${self.regular_price}, lowest ever ${self.lowest_price}"

def find_deals(fits):
    paid = fits[fits["price"] > 0]
    shortlist = paid.sort_values("pct_pos_total", ascending=False).head(5).copy()
    shortlist["today"] = shortlist["appid"].apply(get_today)
    shortlist["lowest"] = shortlist["appid"].apply(get_lowest_ever)
    shortlist = shortlist[shortlist["today"] > 0]

    names = list(shortlist["name"])
    regular = list(shortlist["price"])
    today = list(shortlist["today"])
    lowest = list(shortlist["lowest"])

    picks = []
    for i in range(len(names)):
        picks.append(DealPick(names[i], regular[i], today[i], lowest[i]))
    return picks

def compare_hidden_gems(fits):
    known = fits[fits["owners_low"] > 0]
    gems = known[known["owners_low"] < 1000000]
    hits = known[known["owners_low"] >= 1000000]
    st.text(f"Hidden gems: {len(gems)} games, average rating {round(gems['pct_pos_total'].mean(), 1)}")
    st.text(f"Big hits: {len(hits)} games, average rating {round(hits['pct_pos_total'].mean(), 1)}")
    return gems


# ---------- The page: runs when the student clicks the button ----------

if st.button("Find my games"):
    fits = find_fits(games, MAX_PRICE, SYSTEM)

    st.header("1. Fit")
    st.text(f"{len(fits)} games fit your choices")
    if len(fits) == 0:
        st.text("Try a higher price limit or another genre.")
        st.stop()
    st.dataframe(fits[["name", "price", "pct_pos_total"]])

    st.header("2. Deals today")
    st.text("Asking CheapShark for today's prices. This takes about 20 seconds...")
    picks = find_deals(fits)
    for pick in picks:
        st.text(pick.card())
    st.text("On sale today:")
    for pick in picks:
        if pick.on_sale():
            st.text("- " + pick.name)

    st.header("3. Hidden gems")
    gems = compare_hidden_gems(fits)
    best_gems = gems.sort_values("pct_pos_total", ascending=False).head(5)
    st.dataframe(best_gems[["name", "price", "pct_pos_total"]])
