# app.py

import os
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import squarify
import plotly.express as px
import geopandas
from matplotlib.colors import LogNorm

# -----------------------------------------------------------------------------
# App Configuration
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Global Population Dashboard",
    page_icon="🌍",
    layout="wide"
)

# -----------------------------------------------------------------------------
# Data Loading Functions (Cached for Performance)
# -----------------------------------------------------------------------------

@st.cache_data
def load_data(file_prefix, error_message):
    """Generic function to load and melt World Bank data."""
    try:
        file_name = [f for f in os.listdir('.') if f.startswith(file_prefix)][0]
    except IndexError:
        st.error(error_message)
        st.stop()
    
    df = pd.read_csv(file_name, skiprows=4)
    df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
    df = df.drop(columns=['Indicator Name', 'Indicator Code'], errors='ignore')
    df_melted = pd.melt(df, id_vars=['Country Name', 'Country Code'], var_name='Year')
    df_melted['Year'] = pd.to_numeric(df_melted['Year'], errors='coerce')
    return df_melted.dropna(subset=['Year', 'value'])

@st.cache_data
def load_continent_data():
    """Loads country-to-continent mapping data."""
    url = 'https://raw.githubusercontent.com/dbouquin/IS_608/master/NanosatDB_munging/Countries-Continents.csv'
    return pd.read_csv(url).rename(columns={'Country': 'Country Name'})

@st.cache_data
def load_geospatial_data():
    """Loads geospatial data from the local Natural Earth shapefile."""
    shapefile_path = "ne_110m_admin_0_countries/ne_110m_admin_0_countries.shp"
    try:
        world = geopandas.read_file(shapefile_path)
        world = world.rename(columns={'NAME': 'Country Name'})
        world.loc[world['Country Name'] == 'United States of America', 'Country Name'] = 'United States'
        return world
    except Exception as e:
        st.error(
            f"Could not load geospatial data from '{shapefile_path}'. "
            f"Please ensure the 'ne_110m_admin_0_countries' folder is in the same directory as app.py. Error: {e}"
        )
        return None

# --- Load all datasets with corrected prefixes ---
pop_df = load_data('API_SP.POP.TOTL_DS2_en_csv_v2_', "Population data file not found.").rename(columns={'value': 'Population'})
land_area_df = load_data('API_AG.LND.TOTL.K2_DS2_en_csv_v2_', "Land area data file not found.").rename(columns={'value': 'Land_Area_SqKm'})
urban_df = load_data('API_SP.URB.TOTL.IN.ZS_DS2_en_csv_v2_', "Urbanization data file not found.").rename(columns={'value': 'Urban_Percentage'})
age_0_14_df = load_data('API_SP.POP.0014.TO.ZS_DS2_en_csv_v2_', "Age 0-14 data not found.").rename(columns={'value': 'Age_0_14'})
age_15_64_df = load_data('API_SP.POP.1564.TO.ZS_DS2_en_csv_v2_', "Age 15-64 data not found.").rename(columns={'value': 'Age_15_64'})
age_65_up_df = load_data('API_SP.POP.65UP.TO.ZS_DS2_en_csv_v2_', "Age 65+ data not found.").rename(columns={'value': 'Age_65+'})
continent_df = load_continent_data()
world_gdf = load_geospatial_data()

# --- Pre-processing and Merging ---
latest_year = int(pop_df['Year'].max())
pop_df = pd.merge(pop_df, continent_df, on='Country Name', how='left')
pop_df.loc[pop_df['Country Name'] == 'Russian Federation', 'Continent'] = 'Europe'
pop_df.dropna(subset=['Continent'], inplace=True)
countries_of_interest = ['China', 'India', 'United States', 'Indonesia', 'Pakistan', 'Nigeria', 'Brazil', 'Bangladesh', 'Russian Federation', 'Japan']

# -----------------------------------------------------------------------------
# Sidebar Navigation
# -----------------------------------------------------------------------------
st.sidebar.title("🌍 Navigation")
page = st.sidebar.radio("Go to:", [
    "🏠 Home",
    "🌍 Global Overview",
    "🌎 Continental Analysis",
    "📊 Country Deep Dive",
    "💡 Thematic Insights",
    "📜 Conclusion"
])

# -----------------------------------------------------------------------------
# Main App Pages
# -----------------------------------------------------------------------------
if page == "🏠 Home":
    st.title("🌍 Global Population Dynamics Dashboard")
    st.markdown("### Welcome!")
    st.write(
        "This interactive application provides a comprehensive analysis of global population trends using open-source data from the World Bank."
    )
    st.markdown("---")
    st.subheader("How to Use This Dashboard")
    st.markdown(
        """
        - **Global Overview:** High-level views of the world's population.
        - **Continental Analysis:** Compare population trends across continents.
        - **Country Deep Dive:** In-depth analysis of individual countries.
        - **Thematic Insights:** Explore density, urbanization, and more.
        - **Conclusion:** A summary of the key findings.
        """
    )

elif page == "🌍 Global Overview":
    st.header("🌍 Global Overview")
    st.markdown(f"A high-level look at the world's population in **{latest_year}**.")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Share of World Population")
        latest_pop = pop_df[pop_df['Year'] == latest_year]
        selected_countries_pop = latest_pop[latest_pop['Country Name'].isin(countries_of_interest)]
        rest_of_world_pop = latest_pop['Population'].sum() - selected_countries_pop['Population'].sum()
        plot_data = pd.concat([selected_countries_pop[['Country Name', 'Population']], pd.DataFrame([{'Country Name': 'Rest of World', 'Population': rest_of_world_pop}])], ignore_index=True)
        fig, ax = plt.subplots(figsize=(10, 8))
        ax.pie(plot_data['Population'], labels=plot_data['Country Name'], autopct='%1.1f%%', startangle=90, pctdistance=0.85, colors=sns.color_palette('pastel'))
        centre_circle = plt.Circle((0,0),0.70,fc='white')
        fig.gca().add_artist(centre_circle)
        st.pyplot(fig)
    with col2:
        st.subheader("Top 20 Most Populous Countries")
        top_20 = pop_df[pop_df['Year'] == latest_year].sort_values(by='Population', ascending=False).head(20)
        fig, ax = plt.subplots(figsize=(10, 8))
        squarify.plot(sizes=top_20['Population'], label=top_20['Country Name'], color=sns.color_palette("viridis", len(top_20)), alpha=0.8, ax=ax, text_kwargs={'fontsize':9})
        ax.axis('off')
        st.pyplot(fig)
    
    st.markdown("---")
    st.subheader(f"World Population Density Map ({latest_year})")
    if world_gdf is not None:
        latest_land_area = land_area_df.sort_values('Year').drop_duplicates('Country Name', keep='last')
        latest_pop_density = pd.merge(pop_df[pop_df['Year'] == latest_year], latest_land_area, on='Country Name')
        latest_pop_density['Density'] = latest_pop_density['Population'] / latest_pop_density['Land_Area_SqKm']
        world_merged = world_gdf.merge(latest_pop_density, on='Country Name', how='left')

        fig, ax = plt.subplots(1, 1, figsize=(15, 10))
        world_merged.boundary.plot(ax=ax, linewidth=0.8, color='black')
        world_merged.plot(column='Density', ax=ax, legend=True, cmap='OrRd',
                          norm=LogNorm(vmin=1, vmax=world_merged['Density'].max()),
                          legend_kwds={'label': "Population Density (People per Sq. Km)", 'orientation': "horizontal"},
                          missing_kwds={"color": "lightgrey"})
        ax.set_title(f'World Population Density', fontsize=18)
        ax.set_axis_off()
        st.pyplot(fig)

elif page == "🌎 Continental Analysis":
    st.header("🌎 Continental Analysis")
    st.subheader("Population Growth by Continent")
    regional_pop = pop_df.groupby(['Continent', 'Year'])['Population'].sum().reset_index()
    pivot_df = regional_pop.pivot(index='Year', columns='Continent', values='Population')
    fig, ax = plt.subplots(figsize=(15, 8))
    pivot_df.plot(kind='area', stacked=True, ax=ax, colormap='viridis')
    ax.set_title('Population Growth by Continent (1960-Present)', fontsize=16)
    ax.set_ylabel('Total Population (in Billions)')
    ax.yaxis.set_major_formatter(lambda x, pos: f'{x/1e9:.1f}B')
    st.pyplot(fig)
    st.markdown("---")
    st.subheader(f"Distribution of Country Populations within Continents ({latest_year})")
    latest_pop_continents = pop_df[pop_df['Year'] == latest_year]
    fig, ax = plt.subplots(figsize=(15, 8))
    sns.boxplot(data=latest_pop_continents, x='Continent', y='Population', palette='Set3',
                order=['Asia', 'Africa', 'Europe', 'North America', 'South America', 'Oceania'], ax=ax)
    ax.set_yscale('log')
    ax.set_title(f'Distribution of Country Populations by Continent', fontsize=16)
    ax.set_ylabel('Population (Log Scale)')
    st.pyplot(fig)

elif page == "📊 Country Deep Dive":
    st.header("📊 Country Deep Dive")
    st.subheader("Compare Population Growth Trends")
    all_countries = sorted(pop_df['Country Name'].unique())
    
    # --- THIS IS THE FIX ---
    # Filter the default list to only include countries that are actually in the options
    default_countries = [c for c in countries_of_interest if c in all_countries]
    
    selected_countries = st.multiselect("Select countries:", all_countries, default=default_countries)
    # --- END OF FIX ---

    start_year, end_year = st.slider("Select year range:", int(pop_df['Year'].min()), latest_year, (1960, latest_year))
    if selected_countries:
        df_filtered = pop_df[(pop_df['Country Name'].isin(selected_countries)) & (pop_df['Year'] >= start_year) & (pop_df['Year'] <= end_year)]
        fig = px.line(df_filtered, x='Year', y='Population', color='Country Name', title='Population Growth Over Time')
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("Please select at least one country.")
    st.markdown("---")
    st.subheader("Compare Demographic Structures")
    age_df = pd.merge(age_0_14_df, age_15_64_df, on=['Country Name', 'Year']).merge(age_65_up_df, on=['Country Name', 'Year'])
    latest_age_year = int(age_df['Year'].max())
    st.write(f"Comparing age structures for the latest available year: **{latest_age_year}**")
    col1, col2 = st.columns(2)
    with col1:
        country1_idx = all_countries.index("Nigeria") if "Nigeria" in all_countries else 0
        country1 = st.selectbox("Select Country 1:", all_countries, index=country1_idx)
    with col2:
        country2_idx = all_countries.index("Japan") if "Japan" in all_countries else 1
        country2 = st.selectbox("Select Country 2:", all_countries, index=country2_idx)
    def plot_pyramid(ax, country_name):
        data = age_df[(age_df['Country Name'] == country_name) & (age_df['Year'] == latest_age_year)]
        if not data.empty:
            age_groups = ['Age_0_14', 'Age_15_64', 'Age_65+']
            percentages = data[age_groups].iloc[0].values
            ax.barh(['0-14 Years', '15-64 Years', '65+ Years'], percentages, color=['#66b3ff','#ff9999','#99ff99'])
            ax.set_title(f'{country_name}', fontsize=14)
            ax.set_xlabel('Percentage of Population (%)')
            ax.set_xlim(0, max(data[age_groups].max().max(), 60)) # Dynamic xlim
        else:
            ax.text(0.5, 0.5, "No data available", ha='center')
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), sharex=True)
    plot_pyramid(ax1, country1)
    plot_pyramid(ax2, country2)
    fig.suptitle('Population Structure Comparison', fontsize=18)
    st.pyplot(fig)

elif page == "💡 Thematic Insights":
    st.header("💡 Thematic Insights")
    st.subheader(f"Population Density of Major Countries ({latest_year})")
    latest_land_area = land_area_df.sort_values('Year').drop_duplicates('Country Name', keep='last')
    latest_pop_density = pd.merge(pop_df[pop_df['Year'] == latest_year], latest_land_area, on='Country Name')
    latest_pop_density['Density'] = latest_pop_density['Population'] / latest_pop_density['Land_Area_SqKm']
    density_selected = latest_pop_density[latest_pop_density['Country Name'].isin(countries_of_interest)].sort_values(by='Density', ascending=False)
    fig, ax = plt.subplots(figsize=(12, 7))
    sns.barplot(data=density_selected, x='Density', y='Country Name', palette='cubehelix', ax=ax)
    ax.set_title(f'Population Density (People per Sq. Km)', fontsize=16)
    st.pyplot(fig)
    st.markdown("---")
    st.subheader(f"Urbanization vs. Population Size ({latest_year})")
    urban_latest = urban_df[urban_df['Year'] == latest_year]
    pop_latest = pop_df[pop_df['Year'] == latest_year]
    merged_thematic = pd.merge(pop_latest, urban_latest, on='Country Name')
    fig, ax = plt.subplots(figsize=(14, 9))
    sns.scatterplot(data=merged_thematic, x='Urban_Percentage', y='Population', size='Population',
                    hue='Continent', sizes=(50, 2000), alpha=0.7, ax=ax)
    ax.set_yscale('log')
    ax.set_title('Urbanization vs. Population', fontsize=16)
    ax.set_xlabel('Urban Population (% of Total)')
    ax.set_ylabel('Total Population (Log Scale)')
    ax.legend(title='Continent')
    st.pyplot(fig)
    st.markdown("---")
    st.subheader("The Population Growth Race (1960-Present)")
    st.markdown("Press play to see the changing ranks of the world's 15 most populous countries over time.")
    top_15_names = pop_df[pop_df['Year'] == latest_year].sort_values('Population', ascending=False).head(15)['Country Name'].tolist()
    df_animated = pop_df[pop_df['Country Name'].isin(top_15_names)]
    fig_anim = px.bar(df_animated, x="Population", y="Country Name", orientation='h', animation_frame="Year",
                      color="Continent", hover_name="Country Name", range_x=[0, df_animated['Population'].max()])
    fig_anim.update_layout(yaxis={'categoryorder':'total ascending'})
    st.plotly_chart(fig_anim, use_container_width=True)

elif page == "📜 Conclusion":
    st.header("📜 Conclusion & Key Findings")
    st.markdown("---")
    st.subheader("1. The Great Asian Shift: India's Ascendance")
    st.write("The analysis confirms the most significant demographic event of the century: **India surpassing China** to become the world's most populous nation.")
    st.subheader("2. Two Diverging Demographic Worlds")
    st.write("A stark contrast exists between rapidly growing, youthful nations and aging, stagnating ones. The population pyramids for **Nigeria (youthful)** and **Japan (aging)** vividly illustrate this divide.")
    st.subheader("3. The African Acceleration")
    st.write("While Asia remains the most populous continent, **Africa's population is growing at an accelerating rate**, positioning it as the central locus of future demographic growth.")
    st.subheader("4. Density Provides Critical Context")
    st.write("Raw population numbers don't tell the whole story. A country like **Bangladesh** is far more crowded than much larger nations like China, which is crucial for understanding resource strain.")
    st.subheader("Final Summary")
    st.success("This dashboard transforms raw data into a compelling narrative of our shared demographic past and our diverging futures.")