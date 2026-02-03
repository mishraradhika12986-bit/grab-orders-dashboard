import mysql.connector
import pandas as pd
import streamlit as st
from datetime import datetime
import plotly.express as px

# Server configurations
SERVERS = [
    {
        "host": "172.20.4.236",
        "user": "ShivduttMishra",
        "password": "ShivD#111M",
        "port": 3306,
        "database": "db_grab_prod",
    },
    {
        "host": "172.20.0.37",
        "user": "ShivduttMishra",
        "password": "ShivD#111M",
        "port": 3306,
        "database": "db_grab_prod",
    }
]

# SQL Query (NO CHANGES)
QUERY = """
SELECT 
    om.pos_client_id AS `Client code`, 
    om.pos_restaurant_id AS `Store Code`, 
    om.pos_order_id AS `Shipment ID`, 
    om.oid AS `Grab order#`, 
    CASE om.active
      WHEN 0 THEN 'Not Invoiced'
      WHEN 1 THEN 'Invoiced'
    END AS `Active`, 
    om.order_type AS `Type`,
    CASE om.order_mode
      WHEN 1 THEN 'Forward'
      WHEN 2 THEN 'Reverse'
    END AS `Order mode`,
    om.order_amount AS `Amount`,
    om.pincode AS `Pincode`,
    CASE om.order_status 
      WHEN 1 THEN 'New'
      WHEN 2 THEN 'Assigned' 
      WHEN 3 THEN 'Assigned'
      WHEN 4 THEN 'Assigned'
      WHEN 5 THEN 'Picked'
      WHEN 6 THEN 'Delivered'
      WHEN 10 THEN 'Returned to Store' 
      WHEN 99 THEN 'Cancelled'
      WHEN 9 THEN 'Customer Rejected'
      END AS `Status`,
    om.eid AS `Rider ID`,
    om.pos_order_time AS `Created time`, 
    om.order_last_updated_time AS `Invoiced time`,
    cr.restaurant_name AS `Merchant Name`,
    city.name AS `City Name`
FROM tbl_order_main om
LEFT JOIN tbl_clients_merchants c ON c.client_side_merchant_id = om.pos_restaurant_id
LEFT JOIN tbl_common_restaurants cr ON cr.id = c.merchant_id
LEFT JOIN tbl_common_grab_cities city ON city.id = cr.city_id
WHERE om.pos_client_id IN (2783,2782,2535,2780) 
  AND DATE(om.pos_order_time) = CURDATE() - INTERVAL 0 DAY
  AND om.delivery_rider_type = 0 
  AND om.order_mode IN (1,2)
  AND om.active = 1
  AND om.order_status IN (1,2,3,4,5,6,9,10,99)
GROUP BY om.pos_order_id, om.pos_client_id, om.pos_restaurant_id, om.oid, om.active, 
         om.order_type, om.order_mode, om.order_amount, om.pincode, om.order_status,
         om.eid, om.pos_order_time, om.order_last_updated_time
LIMIT 1000000;
"""

def fetch_data_from_server(server_config):
    """Fetch data from a single server"""
    try:
        connection = mysql.connector.connect(
            host=server_config["host"],
            user=server_config["user"],
            password=server_config["password"],
            port=server_config["port"],
            database=server_config["database"]
        )
        cursor = connection.cursor(dictionary=True)
        cursor.execute(QUERY)
        data = cursor.fetchall()
        cursor.close()
        connection.close()
        return pd.DataFrame(data)
    except Exception as e:
        st.error(f"Error connecting to {server_config['host']}: {str(e)}")
        return pd.DataFrame()

def fetch_all_data():
    """Fetch data from all servers and combine"""
    all_data = []
    progress_bar = st.progress(0)
    
    for i, server in enumerate(SERVERS):
        status_text = st.empty()
        status_text.text(f"Fetching from Server {i+1}: {server['host']}...")
        df = fetch_data_from_server(server)
        if not df.empty:
            all_data.append(df)
            status_text.text(f"✓ Got {len(df)} records from Server {i+1}")
        progress_bar.progress((i+1) / len(SERVERS))
    
    progress_bar.empty()
    
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        combined_df = combined_df.drop_duplicates(subset=['Shipment ID'], keep='first')
        return combined_df
    else:
        return pd.DataFrame()

# 🔥 STREAMLIT MAIN FUNCTION
def main():
    st.set_page_config(
        page_title="Grab Orders Summary", 
        page_icon="🔥",
        layout="wide"
    )
    
    st.title("🔥 GRAB ORDERS SUMMARY DASHBOARD")
    st.markdown("**Today's New Orders | Auto-refresh on button click**")
    st.markdown("---")
    
    # Sidebar for controls
    st.sidebar.header("⚙️ Controls")
    refresh = st.sidebar.button("🔄 Refresh Data", type="primary")
    
    # Main data fetch
    if 'df' not in st.session_state or refresh:
        with st.spinner("📡 Connecting to servers..."):
            df = fetch_all_data()
        
        if df.empty:
            st.error("❌ No data found from any server!")
            st.stop()
        
        st.session_state.df = df
        st.rerun()
    
    df = st.session_state.df
    
    # 🎯 KEY METRICS
    col1, col2, col3, col4, col5 = st.columns(5)
    
    total_orders = len(df)
    new_orders = len(df[df['Status']=='New'])
    delivered = len(df[df['Status']=='Delivered'])
    cancelled = len(df[df['Status']=='Cancelled'])
    unique_clients = df['Client code'].nunique()
    
    with col1:
        st.metric("Total Orders", total_orders)
    with col2:
        st.metric("New Orders", new_orders)
    with col3:
        st.metric("Delivered", delivered)
    with col4:
        st.metric("Cancelled", cancelled)
    with col5:
        st.metric("Clients", unique_clients)
    
    st.markdown("---")
    
    # 📊 SUMMARY SECTION (MAIN CONTENT)
    st.header("📋 NEW ORDERS SUMMARY")
    
    # Filter New orders only
    new_orders_df = df[df['Status'] == 'New']
    
    if new_orders_df.empty:
        st.warning("No NEW orders found today!")
    else:
        # Create groups
        group1 = new_orders_df[new_orders_df['Client code'].isin([2780, 2535])]
        group2 = new_orders_df[new_orders_df['Client code'].isin([2782, 2783])]
        
        # Tabs for clean display
        tab1, tab2 = st.tabs(["👥 Group 2780-2535", "🏪 Group 2782-2783"])
        
        with tab1:
            if not group1.empty:
                st.dataframe(group1, use_container_width=True, hide_index=True)
                st.caption(f"Total: {len(group1)} orders")
            else:
                st.info("No data in this group")
        
        with tab2:
            if not group2.empty:
                st.dataframe(group2, use_container_width=True, hide_index=True)
                st.caption(f"Total: {len(group2)} orders")
            else:
                st.info("No data in this group")
    
    # 💾 DOWNLOAD SECTION
    st.markdown("---")
    st.header("💾 Downloads")
    
    csv_full = df.to_csv(index=False)
    csv_new = new_orders_df.to_csv(index=False)
    
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "📥 Full Data CSV",
            csv_full,
            f"grab_full_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "text/csv"
        )
    with col2:
        st.download_button(
            "📋 New Orders CSV",
            csv_new,
            f"grab_new_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "text/csv"
        )

if __name__ == "__main__":
    main()
