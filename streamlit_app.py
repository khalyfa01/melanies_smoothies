import streamlit as st
from snowflake.snowpark.functions import col
import requests
import pandas as pd
from urllib.parse import quote

st.title(":cup_with_straw: Customize Your Smoothie! :cup_with_straw:")

st.write("Choose the fruits you want in your custom Smoothie!")

name_on_order = st.text_input("Name on Smoothie:")

st.write("The name on your Smoothie will be:", name_on_order)

# Connect to Snowflake
conn = st.connection("snowflake")
session = conn.session()

# Read fruit names and API search terms
my_dataframe = session.table(
    "smoothies.public.fruit_options"
).select(
    col("FRUIT_NAME"),
    col("SEARCH_ON")
)

# Convert Snowpark DataFrame to Pandas DataFrame
pd_df = my_dataframe.to_pandas()

# Display the fruit selection
ingredients_list = st.multiselect(
    "Choose up to 5 ingredients:",
    pd_df["FRUIT_NAME"],
    max_selections=5
)

if ingredients_list:

    ingredients_string = ''

    for fruit_chosen in ingredients_list:

        ingredients_string += fruit_chosen + ' '

        # Get the API search term
        search_on = pd_df.loc[
            pd_df["FRUIT_NAME"] == fruit_chosen,
            "SEARCH_ON"
        ].iloc[0]

        st.subheader(fruit_chosen + " Nutrition Information")

        # Call SmoothieFroot API
        try:
            smoothiefroot_response = requests.get(
                f"https://my.smoothiefroot.com/api/fruit/{quote(str(search_on), safe='')}",
                timeout=10
            )

            smoothiefroot_response.raise_for_status()

            fruit_data = smoothiefroot_response.json()

            if isinstance(fruit_data, dict) and fruit_data.get("nutrition"):
                sf_df = st.dataframe(
                    data=pd.DataFrame(fruit_data),
                    use_container_width=True
                )
            else:
                st.info("Nutrition information is not available for this fruit.")

        except (requests.RequestException, ValueError):
            st.warning("Nutrition information could not be retrieved.")

    # Prepare the insert statement
    my_insert_stmt = """
        insert into smoothies.public.orders(
            ingredients,
            name_on_order
        )
        values (?, ?)
    """

    time_to_insert = st.button("Submit Order")

    if time_to_insert:
        session.sql(
            my_insert_stmt,
            params=[ingredients_string, name_on_order]
        ).collect()

        st.success(
            "Your Smoothie is ordered, " + name_on_order + "!",
            icon="✅"
        )
