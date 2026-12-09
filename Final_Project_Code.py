"""
Name:        Aaron Nahous
Class:       CS 230-6    
Data:        NASA Fireballs (1988-2026), nasa_fireballs.csv
             Source: NASA/JPL Center for Near-Earth Object Studies, Fireball Data
URL:         [https://fireballtimemachine.streamlit.app/]
Description: The Fireball Time Machine lets a user enter their birthday to explore the bright fireballs
            (meteors) that exploded in the Earth's atmosphere around the date entered and in their birth year.
            It details where each happened, how powerful they were compared to other well known explosive events and items
            and whether they happened during the local day or night.

Intended user: A member of the public with no science background who has an interest in fireballs and what may 
               may have happened during their lifetime. Letting the user enter their own birthday creates a more personal 
               connection to it and known comparisons make the energy numbers meaningful.
               Addtionally, this program can be used as an activity in an elementary or middle school class so that 
               students can become more interested in the topic/work by allowing them to interact with the website


Research questions (each answered from the user's inputs):
  1. Time Machine: Which fireballs exploded on or within 'N' days of my birthday
     in any year? What was the biggest fireball of my birth year and where did it
     happen? Did my birth year have more or fewer fireballs than an average year?
  2. Energy Translator: How does the energy of the biggest fireball of my
     birth year, and of the top 'N' biggest fireballs of at least 'minimum kt'
     between 'start year' and 'end year', compare with 'an everyday comparison'?
  3. Day or Night: Of the fireballs of at least 'minimum kt' between 'start year'
     and 'end year' in 'region', how many exploded during local daytime, using
     'daytime hours' as daytime? Was my birth year's biggest fireball a day
     or night event?

Inputs: Sidebar on every page: birthday (date input) and page selector (radio).
          Page 1: days around the birthday (slider).
          Page 2: comparison (selectbox), year range, minimum energy and number of
          fireballs to chart (sliders).
          Page 3: year range, minimum energy and daytime hours (sliders), region (radio).
Cautions: - More fireballs in recent years partly reflects better sensors and more
            complete reporting; records before 1994 are very sparse.
          - 2026 only runs through October, so it is a partial year.
          - Energy is extremely skewed: the 2013 Chelyabinsk fireball (441 kt)
            dwarfs almost all others.
          - Day or night uses approximate local sun time (15 degrees of longitude
            = 1 hour) and ignores time zones, seasons and latitude.
          - Most fireballs explode high over the ocean, so "daytime" does not mean
            anyone saw it.        

AI used:     Claude
References:  Class lecture notes and case studies
"""

import pandas as pd
import streamlit as st
import datetime
import pydeck as pdk
import matplotlib.pyplot as plt

#[DEPLOY] - published on Streamlit Community Cloud: https://fireballtimemachine.streamlit.app/
# Dependencies: requirements.txt lists streamlit, pandas, pydeck and matplotlib so the
# server installs them. Files: the CSV is uploaded next to the app and read with a
# relative path; the file name is all lowercase because the server is case-sensitive.
# For some reason the requirements.txt file was empty after uploading so I had to go into Github 
# and edit the file there to put in the relevant lines to make the app work.
# the lines I needed to enter were the following, each on their own line: streamlit, pandas, pydeck, matplotlib

DATA_FILE = "nasa_fireballs.csv"   # relative path: keep the CSV in the same folder as the app
FIRST_FULL_YEAR = 1994   # records before 1994 are very sparse (5 fireballs from 1988-1993)
LAST_FULL_YEAR = 2025    # 2026 only runs to October, so it is a partial year
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]

#[DICT_DRIVEN] IDENTIFY & EXPLAIN - the keys are the comparison names and the values are their energy in kt of TNT
# This dictionary is used to guide the dropdown menu, the calculations, and the text and chart labels on page 2
# Example: The user chooses Hiroshima to which the dictionary gives 15, the 441 kt Chelyabinsk fireball ÷ 15 = 29.4, 
#          and then the page shows "about 29.4 × Hiroshima atomic bomb (1945)."
# I also added the Minuteman III missile warhead (W87) to show the comparison to readily launchable nuclear equipped 
# missiles. Being able to simply add another entry in the dictionary and having the program automatically update to 
# include it proves why having a dictionary is more efficient

COMPARISONS = {
    "Hiroshima atomic bomb (1945)": 15,        # Los Alamos best estimate
    "One ton of TNT": 0.001,
    "MOAB, the largest U.S. non-nuclear bomb": 0.011,   # 11 tons of TNT
    "2020 Beirut port explosion": 1.0,         # published estimates range from about 0.5 to 1.4 kt
    "1917 Halifax explosion": 2.9,             # Parks Canada
    "Nagasaki atomic bomb (1945)": 21,         # Los Alamos best estimate
    "Minuteman III missile warhead (W87)": 300,   # CSIS Missile Threat: W87 at 300 kt
}


# I rejected the AI's first output and asked AI to replace the chained pandas version with a
# loop and a helper function from class notes, so every step can be traced row by row because
# I didn't fully understand what it gave me

# ORIGINAL AI OUTPUT

# @st.cache_data   # read and clean the file once, not every time a widget changes
# def load_fireballs(path=DATA_FILE):
#     """Load the NASA fireball CSV and return a cleaned DataFrame for all three pages."""
#     df = pd.read_csv(path)

#     # 1. Rename columns: hyphens like "impact-e" can't be used as df.impact-e
#     df = df.rename(columns={
#         "energy": "radiated_energy",   # units of 10^10 joules
#         "impact-e": "impact_kt",       # kilotons of TNT
#         "lat-dir": "lat_dir",
#         "lon-dir": "lon_dir",
#     })

#     # 2. Leave out altitude and velocity: about 1/3 and 2/3 of values are missing,
#     #    and none of the three pages need them
#     df = df.drop(columns=["alt", "vel"])

#     # 3. Convert text to the right types; anything unreadable becomes NaT/NaN
#     df["date"] = pd.to_datetime(df["date"], errors="coerce")
#     for col in ["radiated_energy", "impact_kt", "lat", "lon"]:
#         df[col] = pd.to_numeric(df[col], errors="coerce")
#     df["lat_dir"] = df["lat_dir"].str.strip().str.upper()
#     df["lon_dir"] = df["lon_dir"].str.strip().str.upper()

#     # 4. Drop rows missing anything the app depends on
#     df = df.dropna(subset=["date", "impact_kt", "lat", "lon", "lat_dir", "lon_dir"])

#     # 5. Signed coordinates: south and west become negative (needed for the map and local time)
#     df["lat"] = df["lat"].where(df["lat_dir"] == "N", -df["lat"])
#     df["lon"] = df["lon"].where(df["lon_dir"] == "E", -df["lon"])

#     # 6. Date parts for page 1 (birthday matching and year comparison)
#     df["year"] = df["date"].dt.year
#     df["month"] = df["date"].dt.month
#     df["day"] = df["date"].dt.day
#     df["month_day"] = df["date"].dt.strftime("%m-%d")   # e.g. "03-27"

#     # 7. Local solar time for page 3: each 15 degrees of longitude = 1 hour
#     utc_hour = df["date"].dt.hour + df["date"].dt.minute / 60 + df["date"].dt.second / 3600
#     df["local_hour"] = (utc_hour + df["lon"] / 15) % 24
#     df["day_night"] = "Night"
#     df.loc[(df["local_hour"] >= 6) & (df["local_hour"] < 18), "day_night"] = "Day"

#     # 8. Oldest first, with a fresh 0..n-1 index
#     df = df.sort_values("date").reset_index(drop=True)
#     return df

# SECOND AI VERSION (requested AI to start with a general re-write of the first code it gave me 
# using details that I outlined)
# Turning a positive coordinate into a signed one where S and W directions become negative
def make_signed(value, direction):
    direction = direction.strip().upper()     # " s" -> "S", in case of stray spaces or lowercase
    if direction == "S" or direction == "W":
        return -value
    else:
        return value


# Load the fireball CSV and add the columns the three pages need (altitude and velocity were dropped
# by my choice since they were not needed for the research question)
def load_fireballs(filename=DATA_FILE):
    # read the file; parse_dates turns the date text into real dates
    try:
        df = pd.read_csv(filename, parse_dates=["date"])
    except FileNotFoundError:
        st.error(f"Could not find {filename}. Put it in the same folder as the app.")
        st.stop()   # stop the app here instead of crashing further down

    # altitude and velocity are mostly missing and not used on any page
    df.drop(["alt", "vel"], axis="columns", inplace=True)

    # keep only rows with an impact energy (all rows have one, but this protects the app)
    df = df[df["impact-e"].notna()]

    # build each new column as a list, one value per fireball, then add the lists to df
    signed_lats = []
    signed_lons = []
    years = []
    month_days = []
    local_hours = []
    day_nights = []

    for index, row in df.iterrows():
        lat = make_signed(row["lat"], row["lat-dir"])
        lon = make_signed(row["lon"], row["lon-dir"])

        date = row["date"]
        month_day = f"{date.month:02d}-{date.day:02d}"   # e.g. 2 and 5 -> "02-05"

        # local solar time: each 15 degrees of longitude = 1 hour
        utc_hour = date.hour + date.minute / 60 + date.second / 3600   # 03:20:26 -> 3.34
        local_hour = (utc_hour + lon / 15) % 24        # % 24 wraps 25.5 -> 1.5 and -3 -> 21

        if 6 <= local_hour < 18:
            day_night = "Day"
        else:
            day_night = "Night"

        signed_lats.append(lat)
        signed_lons.append(lon)
        years.append(date.year)
        month_days.append(month_day)
        local_hours.append(local_hour)
        day_nights.append(day_night)

    df["lat"] = signed_lats    # replace the always-positive values with signed ones
    df["lon"] = signed_lons
    df["year"] = years
    df["month_day"] = month_days
    df["local_hour"] = local_hours
    df["day_night"] = day_nights

    df.sort_values("date", inplace=True)   # oldest fireball first
    return df

# ======================================================================
# PAGE 1: TIME MACHINE
# ======================================================================

# Counting fireballs in each year from the first year to the last year (inclusive)

#[LOOP_VS_PANDAS] REVISE / REWRITE - counted fireballs per year with a loop and a
# dictionary instead of the AI's two lists; checked against a pandas filter in Part 3
# ORIGINAL AI VERSION
# def count_per_year(df, first=FIRST_FULL_YEAR, last=LAST_FULL_YEAR):
#     years = []
#     counts = []
#     for year in range(first, last + 1):
#         years.append(year)
#         counts.append(len(df[df["year"] == year]))
#     return years, counts

# MY VERSION
def count_per_year(df, first=FIRST_FULL_YEAR, last=LAST_FULL_YEAR):
    counts = {}
    for year in range(first, last + 1):
        counts[year] = 0                        #start every year at 0
    for index, row in df.iterrows():
        if first <= row["year"] <= last:
            counts[row["year"]] += 1           # add one for this fireball's year
    return counts


# Bar chart of fireballs per year, with the birth year drawn again on top in red
# The birth year being in red helps with ease of visualization for the user and the average line 
# helps them to see how their year compared to the average
def year_chart(years, counts, birth_year, birth_count, average):
    # a flat line needs one y-value per year, all equal to the average
    average_line = []
    for year in years:
        average_line.append(average)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(years, counts, color="steelblue", label="Other years")
    if FIRST_FULL_YEAR <= birth_year <= LAST_FULL_YEAR:
        ax.bar([birth_year], [birth_count], color="red", label=f"{birth_year} (your birth year)")
    ax.plot(years, average_line, color="orange", linestyle="--",
            label=f"Average year ({average:.1f} fireballs)")
    ax.set_title(f"Fireballs recorded per year, {years[0]}-{years[-1]}")
    ax.set_xlabel("Year")
    ax.set_ylabel("Number of fireballs")
    ax.legend()
    return fig


# PyDeck world map of one year's fireballs where the biggest fireball in terms of energy is drawn in red
def year_map(year_df, biggest_date):
    # pydeck can't send pandas dates to the map, so copy the needed values into plain lists
    lats = []
    lons = []
    kts = []
    date_texts = []
    day_nights = []
    radii = []
    for index, row in year_df.iterrows():
        lats.append(row["lat"])
        lons.append(row["lon"])
        kts.append(row["impact-e"])
        date_texts.append(str(row["date"]))     # the date as text, e.g. "2013-02-15 03:20:26"
        day_nights.append(row["day_night"])

        # dot size in meters: bigger energy -> bigger dot; the square root and the cap
        # stop one huge fireball (like Chelyabinsk, 441 kt) from covering a continent
        radius = 200000 + 100000 * row["impact-e"] ** 0.5
        if radius > 800000:
            radius = 800000
        radii.append(radius)

    map_df = pd.DataFrame({"lat": lats, "lon": lons, "kt": kts, "date_text": date_texts,
                           "day_night": day_nights, "radius": radii})

    biggest_df = map_df[map_df["date_text"] == str(biggest_date)]
    others_df = map_df[map_df["date_text"] != str(biggest_date)]

    view_state = pdk.ViewState(latitude=0, longitude=0, zoom=0.5, pitch=0)

    others_layer = pdk.Layer("ScatterplotLayer",
                             data=others_df,
                             get_position="[lon, lat]",
                             get_radius="radius",
                             get_color=[255, 140, 0, 180],   # orange, slightly see-through
                             pickable=True)

    biggest_layer = pdk.Layer("ScatterplotLayer",
                              data=biggest_df,
                              get_position="[lon, lat]",
                              get_radius="radius",
                              get_color=[220, 0, 0],          # red
                              pickable=True)

    tool_tip = {"html": "<b>{date_text}</b> UTC<br/>"
                        "Impact energy: <b>{kt} kt</b> of TNT<br/>"
                        "Local sun time: {day_night}",
                "style": {"backgroundColor": "steelblue",
                          "color": "white"}}

    fireball_map = pdk.Deck(
        map_style=None,
        initial_view_state=view_state,
        layers=[others_layer, biggest_layer],
        tooltip=tool_tip
    )
    return fireball_map


# Page 1: what happened in the sky on your birthday and in your birth year in terms of fireballs?
def time_machine_page(df, birthday):
    st.title("Fireball Time Machine")
    st.write("Fireballs are very bright meteors. U.S. government sensors detect them when "
             "they explode in the atmosphere, usually 20-40 km up. Almost none reach the ground.")

    # ORIGINAL AI VERSION - the birthday input was here, so only page 1 had it:
    # birthday = st.sidebar.date_input("Your birthday:", value=datetime.date(2005, 1, 1), ...)
    # MY CHANGE: moved to the main program and passed in, so all three pages share one birthday
    birth_year = birthday.year
    birthday_text = f"{MONTH_NAMES[birthday.month - 1]} {birthday.day}"   # e.g. "February 15"

    # --- Part 1: fireballs on your birthday in any year ---
    # the slider lets the user decide how many days before and after their
    # birthday to include in the range around their birthday (0 = just the birthday)
    days_range = st.sidebar.slider("Days before and after your birthday:", 0, 7, 0)

    # Making a list of every "MM-DD" date in the window. For example, +-1 day around 02-15 -> ["02-14", "02-15", "02-16"]
    window_days = []
    for offset in range(-days_range, days_range + 1):
        window_date = birthday + datetime.timedelta(days=offset)   # move the date by offset days
        window_days.append(f"{window_date.month:02d}-{window_date.day:02d}")

    if days_range == 0:
        st.header(f"Fireballs on your birthday ({birthday_text})")
        period_text = f"on {birthday_text}"
    else:
        st.header(f"Fireballs within {days_range} day(s) of your birthday ({birthday_text})")
        period_text = f"within {days_range} day(s) of {birthday_text}"

    matches = df[df["month_day"].isin(window_days)]   # keep rows whose month_day is in the list

    if len(matches) == 0:
        st.write(f"No fireballs were recorded {period_text} in any year. "
                 "Try widening the range with the slider in the sidebar.")
    else:
        st.write(f"{len(matches)} fireball(s) exploded {period_text} between 1988 and 2026.")
        #[LIST_COMP] REVISE / REWRITE - replaced the AI's loop with a list comprehension
        # (lists slides) that turns each match's date into text for the table.
        # Example: Timestamp 2013-02-15 03:20:26 -> "2013-02-15 03:20:26"
        
        # ORIGINAL AI VERSION
        # match_dates = []
        # for date in matches["date"]:
        #     match_dates.append(str(date))
        
        # MY VERSION
        match_dates = [str(date) for date in matches["date"]]
        table_df = pd.DataFrame({
            "Date and time (UTC)": match_dates,
            "Impact energy (kt of TNT)": matches["impact-e"].tolist(),
            "Latitude": matches["lat"].tolist(),
            "Longitude": matches["lon"].tolist(),
            "Day or night": matches["day_night"].tolist(),
        })
        st.dataframe(table_df)

    # --- Part 2: the biggest fireball in your birth year, on a map ---
    st.header(f"The biggest fireball of {birth_year}")
    year_df = df[df["year"] == birth_year]

    if len(year_df) == 0:
        st.write(f"No fireballs were recorded in {birth_year}. "
                 "The sensor records begin in 1988 and are very sparse until 1994.")
    else:
        biggest = year_df.sort_values("impact-e", ascending=False).iloc[0]
        st.write(f"On **{biggest['date']} UTC**, a fireball released about "
                 f"**{biggest['impact-e']} kilotons** of TNT-equivalent energy at latitude "
                 f"{biggest['lat']}, longitude {biggest['lon']}.")
        st.write(f"The map shows all {len(year_df)} fireballs of {birth_year}. "
                 "The biggest is red; bigger dots mean more energy. Hover over a dot for details.")
        st.pydeck_chart(year_map(year_df, biggest["date"]))

    # --- Part 3: your birth year compared with an average year ---
    st.header("Your birth year compared with an average year")
    year_counts = count_per_year(df)              # dictionary: {1994: 7, 1995: 9, ...}
    years = list(year_counts.keys())              # [1994, 1995, ...] for the chart's x-axis
    counts = list(year_counts.values())           # [7, 9, ...] for the bar heights
    average = sum(counts) / len(counts)
    birth_count = len(year_df)

    if FIRST_FULL_YEAR <= birth_year <= LAST_FULL_YEAR:
        difference = birth_count - average
        if difference > 0:
            st.write(f"{birth_year} had **{birth_count}** fireballs, "
                     f"**{difference:.1f} more** than the average year ({average:.1f}).")
        elif difference < 0:
            st.write(f"{birth_year} had **{birth_count}** fireballs, "
                     f"**{-difference:.1f} fewer** than the average year ({average:.1f}).")
        else:
            st.write(f"{birth_year} had exactly the average number of fireballs ({average:.1f}).")
        
        loop_count = year_counts[birth_year]   # from the loop + dictionary
        pandas_count = len(year_df)            # from the pandas filter df[df["year"] == birth_year]
        if loop_count == pandas_count:
            st.caption(f"Check: the loop count ({loop_count}) matches the pandas count ({pandas_count}).")
        else:
            st.warning(f"Counts differ: loop {loop_count}, pandas {pandas_count}.")
    
    else:
        st.write(f"{birth_year} had **{birth_count}** recorded fireballs. It is outside "
                 f"{FIRST_FULL_YEAR}-{LAST_FULL_YEAR}, the years used for the average "
                 f"({average:.1f} per year), so it isn't highlighted on the chart.")

    st.pyplot(year_chart(years, counts, birth_year, birth_count, average))
    st.write("*Caution: more fireballs in recent years partly reflects better sensors and more "
             "complete reporting, not necessarily more fireballs. The average uses "
             f"{FIRST_FULL_YEAR}-{LAST_FULL_YEAR}; 2026 is left out because it is a partial year.*")


#[REUSE_FUNC] REVISE / REWRITE - filter_fireballs() returns the fireballs between start_year and
# end_year (inclusive) that released at least min_kt kilotons of energy. The same filter was written out
# three times on pages 2 and 3, so one function now serves both pages and three analyses:
#   page 2 "chosen"   - fireballs in the years AND above the minimum energy (table, chart, average)
#   page 2 "in_years" - every fireball in the years, for the "X of Y fireballs" sentence
#   page 3 "chosen"   - fireballs in the years AND above the minimum energy (day/night charts and map)
# The default parameter min_kt=0.0 has a real job: page 2's "in_years" call leaves it out, and because
# no fireball has negative energy, a minimum of 0.0 keeps every fireball in those years.
# Example: three fireballs: 1999 (0.3 kt), 2005 (0.5 kt), 2013 (441 kt)
#          filter_fireballs(df, 2000, 2025, 1.0) -> years keep 2005 and 2013 -> energy keeps only 2013 -> 1 row
#          filter_fireballs(df, 2000, 2025)      -> years keep 2005 and 2013 -> min_kt = 0.0 keeps both -> 2 rows

# ORIGINAL AI VERSION (the same filter was written out on pages 2 and 3):
# chosen = df[(df["year"] >= start_year) & (df["year"] <= end_year) & (df["impact-e"] >= min_kt)]
# in_years = df[(df["year"] >= start_year) & (df["year"] <= end_year)]
# MY VERSION
def filter_fireballs(df, start_year, end_year, min_kt=0.0):
    in_range = (df["year"] >= start_year) & (df["year"] <= end_year)   # True for rows inside the years
    big_enough = df["impact-e"] >= min_kt                               # True for rows with enough energy
    return df[in_range & big_enough]                                    # keep rows where both are True

# ======================================================================
# PAGE 2: ENERGY TRANSLATOR
# ======================================================================

# Describing a fireball's energy compared to something people are more familiar with and can picture
def compare_text(fireball_kt, comparison_name):
    ratio = fireball_kt / COMPARISONS[comparison_name]
    if ratio >= 100:
        return f"about {ratio:,.0f} × {comparison_name}"          # 1200.0 -> "1,200"
    elif ratio >= 1:
        return f"about {ratio:.1f} × {comparison_name}"           # 29.4
    elif ratio >= 0.001:
        return f"about {ratio * 100:.1f}% of {comparison_name}"   # 0.08 -> "8.0%"
    else:
        return f"about {ratio * 100:.3f}% of {comparison_name}"   # 0.00043 -> "0.043%"

# Horizontal bar chart of the biggest fireballs, measured in the chosen comparison
# The bar chart was initially done using streamlit but errors were run into and so I opted to use
# matplotlib instead
def energy_chart(labels, multiples, comparison):
    fig, ax = plt.subplots(figsize=(10, 5))
    # barh draws the first item at the bottom, so reverse the lists to put the biggest on top
    ax.barh(labels[::-1], multiples[::-1], color="darkorange")
    # dashed line at 1: bars past it released more energy than one comparison
    ax.axvline(1, color="steelblue", linestyle="--", label=f"1 × {comparison}")
    ax.set_title(f"Biggest fireballs, measured in units of: {comparison}")
    ax.set_xlabel(f"Energy (how many times {comparison})")
    ax.set_ylabel("Fireball date and time (UTC)")
    ax.legend()
    fig.tight_layout()   # make room for the long date labels on the left
    return fig

#[MANUAL_CALC] IDENTIFY & EXPLAIN - average_energy() finds the average impact energy (kt of TNT)
# of the fireballs chosen on page 2 using only a for loop, a running total and a counter.
# On page 2 the result is compared with pandas' .mean() on the same fireballs to prove the loop is correct.
# If the two averages match, the page shows a "Check" caption, and if not it shows a warning
# Example: kt_values = [2.0, 4.0, 6.0]
#          start:        total = 0,    count = 0
#          after 2.0:    total = 2.0,  count = 1
#          after 4.0:    total = 6.0,  count = 2
#          after 6.0:    total = 12.0, count = 3
#          12.0 ÷ 3 = 4.0, the same as pd.Series([2.0, 4.0, 6.0]).mean() = 4.0

def average_energy(kt_values):
    total = 0
    count = 0
    for kt in kt_values:
        total += kt          # add this fireball's energy to the running total
        count += 1           # count one more fireball
    if count == 0:
        return 0             # avoid dividing by zero
    return total / count     # e.g. 42.0 kt / 10 fireballs = 4.2 kt

# Page 2: how big were the fireballs in quantities/units of other explosions people can picture?
def energy_page(df, birthday):
    st.title("Energy Translator")
    st.write("Fireball energy is measured in kilotons (kt) of TNT where 1 kt is the energy of "
             "1,000 tons of TNT exploding. This page turns those numbers into comparisons!\n" \
             "Choose a comparison in the sidebar to display.")

    # inputs
    comparison = st.sidebar.selectbox("Compare fireballs with:", list(COMPARISONS.keys()))
    start_year, end_year = st.sidebar.slider("Years:", 1988, 2026, (1994, 2025))
    min_kt = st.sidebar.slider("Minimum fireball energy (kt):", 0.0, 50.0, 1.0, 0.5)
    top_n = st.sidebar.slider("How many of the biggest fireballs to chart:", 3, 20, 10)

    comparison_kt = COMPARISONS[comparison]
    st.write(f"**{comparison}** = {comparison_kt} kt of TNT.")

    # --- Part 1: the biggest fireball of your birth year, translated ---
    birth_year = birthday.year
    st.header(f"Your birth year's biggest fireball ({birth_year})")
    year_df = df[df["year"] == birth_year]
    if len(year_df) == 0:
        st.write(f"No fireballs were recorded in {birth_year}, so there is nothing to translate. "
                 "The records begin in 1988.")
    else:
        biggest = year_df.sort_values("impact-e", ascending=False).iloc[0]
        st.write(f"The biggest fireball of {birth_year} ({biggest['date']} UTC) released "
                 f"{biggest['impact-e']} kt: **{compare_text(biggest['impact-e'], comparison)}**.")

    # --- Part 2: fireballs above the minimum energy in the chosen years ---
    st.header(f"Fireballs of at least {min_kt} kt, {start_year}-{end_year}")
    st.write(f"{min_kt} kt is {compare_text(min_kt, comparison)}.")

    chosen = filter_fireballs(df, start_year, end_year, min_kt)

    if len(chosen) == 0:
        st.write("No fireballs match these choices. Try a lower minimum energy or a wider range of years.")
        return   # nothing else to show on this page

    in_years = filter_fireballs(df, start_year, end_year)    # no min_kt -> default 0.0 keeps every fireball
    st.write(f"**{len(chosen)}** of the {len(in_years)} fireballs in these years released "
             f"at least {min_kt} kt.")

    # average energy of the chosen fireballs: my loop vs. pandas
    loop_average = average_energy(chosen["impact-e"].tolist())
    pandas_average = chosen["impact-e"].mean()
    st.write(f"Average energy of these fireballs: **{loop_average:.1f} kt**, "
             f"{compare_text(loop_average, comparison)}.")
    if round(loop_average, 3) == round(pandas_average, 3):
        st.caption(f"Check: the loop average ({loop_average:.3f}) matches pandas .mean() ({pandas_average:.3f}).")
    else:
        st.warning(f"Averages differ: loop {loop_average:.3f}, pandas {pandas_average:.3f}.")

    # table of the biggest ones, with energy in kt and in the chosen comparison
    biggest_df = chosen.sort_values("impact-e", ascending=False).head(top_n)
    multiples = []
    labels = []
    for index, row in biggest_df.iterrows():
        multiples.append(round(row["impact-e"] / comparison_kt, 3))
        labels.append(str(row["date"]))

    units = f"Energy in units of: {comparison}"
    table_df = pd.DataFrame({
        "Date and time (UTC)": labels,
        "Energy (kt of TNT)": biggest_df["impact-e"].tolist(),
        units: multiples,
        "Latitude": biggest_df["lat"].tolist(),
        "Longitude": biggest_df["lon"].tolist(),
    })
    st.subheader(f"Biggest fireballs (showing {len(biggest_df)})")
    st.dataframe(table_df)

    # bar chart of the biggest fireballs in the chosen comparison units (see energy_chart).
    st.pyplot(energy_chart(labels, multiples, comparison))
    st.write("One very large fireball can make the others look tiny; lower the number of "
             "fireballs or change the years to compare the rest.")

# ======================================================================
# PAGE 3: DAY OR NIGHT
# ======================================================================

# Turning a decimal hour into 24h time, e.g. 7.41 -> "07:24"
def hour_text(hour):
    whole_hours = int(hour)                          # 7.41 -> 7
    minutes = int((hour - whole_hours) * 60)         # 0.41 of an hour -> 24 minutes
    return f"{whole_hours:02d}:{minutes:02d}"


# Stacked bar chart: displays the number of fireballs at each local hour, day hours and night hours
# in two colors
def hour_chart(local_hours, day_start, day_end):
    # count fireballs in each hour 0-23 (hour 7 means 07:00-07:59)
    hour_counts = {}
    for hour in range(24):
        hour_counts[hour] = 0
    for hour in local_hours:
        hour_counts[int(hour)] += 1

    # split the counts into a day series and a night series (each hour is in only one)
    hours = list(range(24))
    day_counts = []
    night_counts = []
    for hour in hours:
        if day_start <= hour < day_end:
            day_counts.append(hour_counts[hour])
            night_counts.append(0)
        else:
            day_counts.append(0)
            night_counts.append(hour_counts[hour])

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(hours, night_counts, color="midnightblue", label="Night")
    ax.bar(hours, day_counts, color="gold", bottom=night_counts, label="Day")
    ax.set_xticks(range(0, 24, 2))
    ax.set_ylim(0, max(hour_counts.values()) * 1.25)   # leave room above the bars for the legend
    ax.set_title("Fireballs by estimated local sun time")
    ax.set_xlabel("Local sun time (hour of the day)")
    ax.set_ylabel("Number of fireballs")
    ax.legend()
    return fig


# Pie chart displaying the day / night split of the fireballs
def day_night_pie(day_count, night_count):
    fig, ax = plt.subplots()
    ax.pie([day_count, night_count], labels=["Day", "Night"],
           colors=["gold", "midnightblue"], autopct="%.1f%%",
           textprops={"color": "gray"})
    ax.axis("equal")   # keep the pie round
    return fig


# PyDeck map of fireballs: This displays gold dots for fireballs that happened during the day
# and blue dots for those at night
def day_night_map(chosen_df, day_start, day_end):
    lats = []
    lons = []
    kts = []
    date_texts = []
    time_texts = []
    labels = []
    for index, row in chosen_df.iterrows():
        lats.append(row["lat"])
        lons.append(row["lon"])
        kts.append(row["impact-e"])
        date_texts.append(str(row["date"]))
        time_texts.append(hour_text(row["local_hour"]))
        if day_start <= row["local_hour"] < day_end:
            labels.append("Day")
        else:
            labels.append("Night")

    map_df = pd.DataFrame({"lat": lats, "lon": lons, "kt": kts, "date_text": date_texts,
                           "local_time": time_texts, "label": labels})
    day_df = map_df[map_df["label"] == "Day"]
    night_df = map_df[map_df["label"] == "Night"]

    view_state = pdk.ViewState(latitude=0, longitude=0, zoom=0.5, pitch=0)
    day_layer = pdk.Layer("ScatterplotLayer", data=day_df, get_position="[lon, lat]",
                          get_radius=250000, get_color=[255, 200, 0, 200], pickable=True)
    night_layer = pdk.Layer("ScatterplotLayer", data=night_df, get_position="[lon, lat]",
                            get_radius=250000, get_color=[40, 40, 160, 200], pickable=True)

    tool_tip = {"html": "<b>{date_text}</b> UTC<br/>"
                        "Local sun time: <b>{local_time}</b> ({label})<br/>"
                        "Impact energy: {kt} kt",
                "style": {"backgroundColor": "steelblue",
                          "color": "white"}}

    return pdk.Deck(map_style=None, initial_view_state=view_state,
                    layers=[day_layer, night_layer], tooltip=tool_tip)


# Page 3: When did each fireball happen? During the local day or night?
def day_night_page(df, birthday):
    st.title("Day or Night?")
    st.write("Each fireball's time is recorded in UTC. This page estimates the local sun time "
             "where it exploded where every 15° of longitude is one hour "
             "(local hour = UTC hour + longitude / 15).")

    # inputs
    start_year, end_year = st.sidebar.slider("Years to include:", 1988, 2026, (1988, 2026))
    min_kt = st.sidebar.slider("Minimum fireball energy (kt):", 0.0, 5.0, 0.0, 0.1)
    region = st.sidebar.radio("Region:", ["Whole world", "Northern Hemisphere", "Southern Hemisphere"])
    day_start, day_end = st.sidebar.slider("Count as daytime (local hours):", 0, 24, (6, 18))

    # filter the fireballs
    chosen = filter_fireballs(df, start_year, end_year, min_kt)
    if region == "Northern Hemisphere":
        chosen = chosen[chosen["lat"] >= 0]
    elif region == "Southern Hemisphere":
        chosen = chosen[chosen["lat"] < 0]

    if len(chosen) == 0:
        st.write("No fireballs match these choices. Try a wider range of years or a lower minimum energy.")
        return

    # label each chosen fireball Day or Night using the user's daytime hours
    labels = []
    for hour in chosen["local_hour"]:
        if day_start <= hour < day_end:
            labels.append("Day")
        else:
            labels.append("Night")

    day_count = labels.count("Day")
    night_count = labels.count("Night")

    # --- Part 1: the answer in numbers ---
    st.header(f"{region}, {start_year}-{end_year}, at least {min_kt} kt")
    if len(chosen) == 1:
        fireball_word = "fireball"     # exactly one: singular
    else:
        fireball_word = "fireballs"    # zero or many: plural
    st.write(f"Of **{len(chosen)}** {fireball_word}, **{day_count}** happened during local daytime "
             f"({day_start}:00-{day_end}:00) and **{night_count}** at night.")

    # the user's birth-year fireball, from page 1
    year_df = df[df["year"] == birthday.year]
    if len(year_df) > 0:
        biggest = year_df.sort_values("impact-e", ascending=False).iloc[0]
        if day_start <= biggest["local_hour"] < day_end:
            when = "daytime"
        else:
            when = "night"
        st.write(f"The biggest fireball of your birth year ({birthday.year}) exploded at about "
                 f"**{hour_text(biggest['local_hour'])}** local sun time, during the **{when}**.")

    # --- Part 2: charts ---
    st.header("When during the day?")
    st.pyplot(hour_chart(chosen["local_hour"].tolist(), day_start, day_end))
    st.pyplot(day_night_pie(day_count, night_count))

    # --- Part 3: map ---
    st.header("Where?")
    st.write("Gold dots happened during the day, blue dots at night. Hover over a dot for its local time.")
    st.pydeck_chart(day_night_map(chosen, day_start, day_end))

    st.write("*Caution: this is sun time, not clock time. It ignores time zones and daylight saving, "
             "and sunrise and sunset change with latitude and season. Near the poles there can be "
             "months of daylight or darkness. Most fireballs explode over the ocean, so 'day' means "
             "it was light there, not that anyone saw it.*")

# ======================================================================
# MAIN PROGRAM: sidebar navigation between pages
# ======================================================================
df = load_fireballs()

st.sidebar.header("Fireball Explorer")
birthday = st.sidebar.date_input("Your birthday:", value=datetime.date(2005, 1, 1),
                                 min_value=datetime.date(1900, 1, 1),
                                 max_value=datetime.date.today())
page = st.sidebar.radio("Choose a page:", ["Time Machine", "Energy Translator", "Day or Night"])

if page == "Time Machine":
    time_machine_page(df, birthday)
elif page == "Energy Translator":
    energy_page(df, birthday)
else:
    day_night_page(df, birthday)
