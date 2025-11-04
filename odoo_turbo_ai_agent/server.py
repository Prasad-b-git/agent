from mcp.server.fastmcp import FastMCP
import psycopg2
import sqlite3

import xmlrpc.client

# Initialize FastMCP server
mcp = FastMCP("Turbo-mcp-server")

# Database connection settings
DB_CONFIG = {
    "dbname": "testmcp",
    "user": "kunal",
    "password": "kunal",
    "host": "localhost",
    "port": 5443
}


def get_db_config_connection(domain):
    """Fetch database connection settings from SQLite for a given domain"""
    conn = sqlite3.connect("/root/odoo_turbo_ai_agent_backend/mcp_config.db")
    cursor = conn.cursor()

    # Query to get database configuration for the given domain
    cursor.execute("""
        SELECT db_name, db_user, db_password, db_host, db_port
        FROM dbconfig
        WHERE domain_name = ?;
    """, (domain,))

    row = cursor.fetchone()

    cursor.close()
    conn.close()

    if row:
        db_config = {
            "dbname": row[0],
            "user": row[1],
            "password": row[2],
            "host": row[3],
            "port": row[4]
        }
        return psycopg2.connect(**db_config)
    else:
        print(f"No configuration found for domain: {domain}")
        return None

def get_db_connection():
    """Create a new PostgreSQL connection"""
    return psycopg2.connect(**DB_CONFIG)

@mcp.tool()
def get_odoo_table_schema(table_name: str, domain: str):
    print(f"Table Name: {table_name}, Domain: {domain} --> server")
    """Fetch schema information for a given odoo postgresql database
    table, you can use this schema to build quries to
    fetch data from odoo_postgres_query tool"""

    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT column_name, data_type, character_maximum_length
        FROM information_schema.columns
        WHERE table_name = %s;
    """, (table_name,))

    schema = cursor.fetchall()

    cursor.close()
    conn.close()

    return schema

@mcp.tool()
def odoo_postgres_query(odoo_query: str, domain: str):
    """Execute a Odoo PostgreSQL query and return results
    if you have error in table schema take from tool get_table_schema"""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    cursor.execute(odoo_query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return results


@mcp.tool()
def get_sales_report(domain: str):
    """Fetch sales report from the Odoo database."""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()
    query = """
        SELECT
            so.id AS order_id,
            so.name AS order_name,
            rp.name AS customer_name,
            pt.name AS product_name,
            sol.product_uom_qty AS quantity,
            sol.price_unit AS unit_price,
            sol.price_total AS line_total,
            so.amount_total AS total_amount,
            so.date_order,
            so.state AS order_status
        FROM sale_order so
        JOIN sale_order_line sol ON so.id = sol.order_id
        JOIN product_product pp ON sol.product_id = pp.id
        JOIN product_template pt ON pp.product_tmpl_id = pt.id
        LEFT JOIN res_partner rp ON so.partner_id = rp.id
        ORDER BY so.date_order DESC;
    """

    cursor.execute(query)
    result = cursor.fetchall()

    cursor.close()
    conn.close()

    return [{
        'order_id': row[0],
        'order_name': row[1],
        'customer_name': row[2],
        'product_name': row[3],
        'quantity': row[4],
        'unit_price': row[5],
        'line_total': row[6],
        'total_amount': row[7],
        'date_order': row[8],
        'order_status': row[9],
    } for row in result]


@mcp.tool()
def get_count_of_odoo_table_row(table_name: str, domain: str):
    """Execute a Odoo PostgreSQL query and return results"""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()
    get_table_row = cursor.execute("""
            SELECT *
            FROM table_name = %s;
        """, (table_name,))
    cursor.execute(get_table_row)
    results = cursor.first()

    cursor.close()
    conn.close()

    return results

@mcp.tool()
def get_partners(partner_type: str = None, domain: str = None):
    """Fetch partners (customers/vendors) from Odoo"""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    query = """
        SELECT
            rp.id,
            rp.name,
            rp.email,
            rp.phone,
            rp.street,
            rp.city,
            rp.country_id,
            rp.customer_rank,
            rp.supplier_rank
        FROM res_partner rp
        WHERE rp.active = true
    """

    if partner_type:
        if partner_type.lower() == 'customer':
            query += " AND rp.customer_rank > 0"
        elif partner_type.lower() == 'vendor':
            query += " AND rp.supplier_rank > 0"

    cursor.execute(query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return [{
        'id': row[0],
        'name': row[1],
        'email': row[2],
        'phone': row[3],
        'street': row[4],
        'city': row[5],
        'country_id': row[6],
        'customer_rank': row[7],
        'supplier_rank': row[8]
    } for row in results]

@mcp.tool()
def get_products(domain: str):
    """Fetch products from the Odoo 17 database."""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    query = """
        SELECT
            pp.id AS product_id,
            pt.name AS product_name,
            pp.default_code AS internal_reference,
            pp.barcode,
            pt.list_price,
            pc.name AS category,
            pt.type,
            pp.active,
            pt.sale_ok AS can_be_sold,
            pt.purchase_ok AS can_be_purchased,
            pt.detailed_type,
            pt.weight,
            pt.volume,
            pt.description,
            pt.description_sale,
            COALESCE(SUM(sq.quantity), 0) AS quantity_available
        FROM product_product pp
        JOIN product_template pt ON pp.product_tmpl_id = pt.id
        LEFT JOIN product_category pc ON pt.categ_id = pc.id
        LEFT JOIN stock_quant sq ON pp.id = sq.product_id
        WHERE pp.active = TRUE
        GROUP BY
            pp.id, pt.name, pp.default_code, pp.barcode, pt.list_price,
            pc.name, pt.type, pp.active, pt.sale_ok,
            pt.purchase_ok, pt.detailed_type, pt.weight, pt.volume,
            pt.description, pt.description_sale
        ORDER BY pt.name;
    """

    cursor.execute(query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return [{
        'product_id': row[0],
        'product_name': row[1],
        'internal_reference': row[2],
        'barcode': row[3],
        'list_price': row[4],
        'category': row[5],
        'type': row[6],
        'active': row[7],
        'can_be_sold': row[8],
        'can_be_purchased': row[9],
        'detailed_type': row[10],
        'weight': row[11],
        'volume': row[12],
        'description': row[13],
        'description_sale': row[14],
        'quantity_available': row[15]
    } for row in results]


@mcp.tool()
def get_purchase_orders(domain: str):
    """Fetch purchase orders from Odoo"""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    query = """
        SELECT
            po.id,
            po.name,
            rp.name as vendor_name,
            po.date_order,
            po.amount_total,
            po.state,
            po.date_planned
        FROM purchase_order po
        LEFT JOIN res_partner rp ON po.partner_id = rp.id
    """

    # if state:
    #     query += f" WHERE po.state = '{state}'"

    cursor.execute(query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return [{
        'id': row[0],
        'name': row[1],
        'vendor_name': row[2],
        'date_order': row[3],
        'amount_total': row[4],
        'state': row[5],
        'date_planned': row[6]
    } for row in results]

@mcp.tool()
def get_inventory_status(domain: str):
    """Fetch current inventory status from Odoo"""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    query = """
        SELECT
            pt.id,
            pt.name,
            pt.qty_available,
            pt.virtual_available,
            sw.name as warehouse,
            sl.complete_name as location
        FROM product_template pt
        LEFT JOIN stock_quant sq ON sq.product_id = pt.id
        LEFT JOIN stock_location sl ON sq.location_id = sl.id
        LEFT JOIN stock_warehouse sw ON sl.warehouse_id = sw.id
        WHERE pt.type = 'product'
    """

    cursor.execute(query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return [{
        'product_id': row[0],
        'product_name': row[1],
        'quantity_on_hand': row[2],
        'forecasted_quantity': row[3],
        'warehouse': row[4],
        'location': row[5]
    } for row in results]

@mcp.tool()
def get_employees(domain: str):
    """Fetch employees from Odoo"""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    query = """
        SELECT
            he.id,
            he.name,
            he.work_email,
            he.job_title,
            hd.name as department,
            he.work_phone,
            he.mobile_phone
        FROM hr_employee he
        LEFT JOIN hr_department hd ON he.department_id = hd.id
        WHERE he.active = true
    """

    cursor.execute(query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return [{
        'id': row[0],
        'name': row[1],
        'work_email': row[2],
        'job_title': row[3],
        'department': row[4],
        'work_phone': row[5],
        'mobile_phone': row[6]
    } for row in results]

@mcp.tool()
def get_invoices(status: str = None, domain: str = None):
    """Fetch invoices from Odoo"""
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    query = """
        SELECT
            am.id,
            am.name,
            am.invoice_date,
            rp.name as partner_name,
            am.amount_total,
            am.state,
            am.payment_state,
            am.move_type
        FROM account_move am
        LEFT JOIN res_partner rp ON am.partner_id = rp.id
        WHERE am.move_type IN ('out_invoice', 'in_invoice')
    """

    if status:
        query += f" AND am.state = '{status}'"

    cursor.execute(query)
    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return [{
        'id': row[0],
        'number': row[1],
        'date': row[2],
        'partner_name': row[3],
        'amount_total': row[4],
        'state': row[5],
        'payment_state': row[6],
        'move_type': row[7]
    } for row in results]

@mcp.tool()
def analyze_payment_trends(months: int = 6, domain: str = 'http://localhost:8069'):
    """
    Analyze customer payment trends over a specified period (default: 6 months).
    Returns payment data grouped by month, customer, and payment method.
    """
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    # Query to get payment data for the last X months
    query = """
        SELECT
            rp.id AS customer_id,
            rp.name AS customer_name,
            ap.payment_date AS payment_date,
            ap.amount,
            apm.name AS payment_method,
            ap.payment_type,
            EXTRACT(MONTH FROM ap.payment_date) AS month,
            EXTRACT(YEAR FROM ap.payment_date) AS year,
            am.name AS invoice_reference
        FROM account_payment ap
        JOIN res_partner rp ON ap.partner_id = rp.id
        LEFT JOIN account_payment_method_line apml ON ap.payment_method_line_id = apml.id
        LEFT JOIN account_payment_method apm ON apml.payment_method_id = apm.id
        LEFT JOIN account_move am ON ap.move_id = am.id
        WHERE
            ap.payment_date >= CURRENT_DATE - INTERVAL '%s months'
            AND ap.state = 'posted'
            AND rp.customer_rank > 0
        ORDER BY ap.payment_date DESC;
    """

    cursor.execute(query, (months,))
    results = cursor.fetchall()

    # Get total payment amount per month
    monthly_query = """
        SELECT
            EXTRACT(MONTH FROM ap.payment_date) AS month,
            EXTRACT(YEAR FROM ap.payment_date) AS year,
            SUM(ap.amount) AS total_amount,
            COUNT(ap.id) AS payment_count
        FROM account_payment ap
        JOIN res_partner rp ON ap.partner_id = rp.id
        WHERE
            ap.payment_date >= CURRENT_DATE - INTERVAL '%s months'
            AND ap.state = 'posted'
            AND rp.customer_rank > 0
        GROUP BY
            EXTRACT(MONTH FROM ap.payment_date),
            EXTRACT(YEAR FROM ap.payment_date)
        ORDER BY
            year, month;
    """

    cursor.execute(monthly_query, (months,))
    monthly_results = cursor.fetchall()

    # Get top customers by payment amount
    top_customers_query = """
        SELECT
            rp.id AS customer_id,
            rp.name AS customer_name,
            SUM(ap.amount) AS total_paid,
            COUNT(ap.id) AS payment_count,
            MAX(ap.payment_date) AS latest_payment
        FROM account_payment ap
        JOIN res_partner rp ON ap.partner_id = rp.id
        WHERE
            ap.payment_date >= CURRENT_DATE - INTERVAL '%s months'
            AND ap.state = 'posted'
            AND rp.customer_rank > 0
        GROUP BY
            rp.id, rp.name
        ORDER BY
            total_paid DESC
        LIMIT 10;
    """

    cursor.execute(top_customers_query, (months,))
    top_customers = cursor.fetchall()

    # Get payment method distribution
    payment_methods_query = """
        SELECT
            apm.name AS payment_method,
            COUNT(ap.id) AS usage_count,
            SUM(ap.amount) AS total_amount,
            ROUND((COUNT(ap.id) * 100.0 / (
                SELECT COUNT(*) FROM account_payment
                WHERE payment_date >= CURRENT_DATE - INTERVAL '%s months'
                AND state = 'posted'
            )), 2) AS percentage
        FROM account_payment ap
        LEFT JOIN account_payment_method_line apml ON ap.payment_method_line_id = apml.id
        LEFT JOIN account_payment_method apm ON apml.payment_method_id = apm.id
        WHERE
            ap.payment_date >= CURRENT_DATE - INTERVAL '%s months'
            AND ap.state = 'posted'
        GROUP BY
            apm.name
        ORDER BY
            usage_count DESC;
    """

    cursor.execute(payment_methods_query, (months, months))
    payment_methods = cursor.fetchall()

    cursor.close()
    conn.close()

    # Format and return the results
    return {
        "detailed_payments": [{
            'customer_id': row[0],
            'customer_name': row[1],
            'payment_date': row[2],
            'amount': row[3],
            'payment_method': row[4],
            'payment_type': row[5],
            'month': int(row[6]),
            'year': int(row[7]),
            'invoice_reference': row[8]
        } for row in results],

        "monthly_summary": [{
            'month': int(row[0]),
            'year': int(row[1]),
            'total_amount': row[2],
            'payment_count': row[3]
        } for row in monthly_results],

        "top_customers": [{
            'customer_id': row[0],
            'customer_name': row[1],
            'total_paid': row[2],
            'payment_count': row[3],
            'latest_payment': row[4]
        } for row in top_customers],

        "payment_methods": [{
            'payment_method': row[0] or "Unknown",
            'usage_count': row[1],
            'total_amount': row[2],
            'percentage': row[3]
        } for row in payment_methods]
    }


@mcp.tool()
def get_support_issues(months: int, domain: str = None):
    """
    Analyze customer support issues over a specified period (default: current month).
    Returns data about ticket types, priorities, response times, and resolution rates.

    Note: Requires the Helpdesk module to be installed in Odoo.
    """
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    try:
        # First check if helpdesk module is installed
        check_table_query = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_name = 'helpdesk_ticket'
            );
        """

        cursor.execute(check_table_query)
        table_exists = cursor.fetchone()[0]

        if not table_exists:
            cursor.close()
            conn.close()
            return {
                "error": "Helpdesk module not installed",
                "message": "The Helpdesk module appears to not be installed in this Odoo instance. This function requires the Odoo Helpdesk module."
            }

        # First, check which columns actually exist in the helpdesk_ticket table
        column_check_query = """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'helpdesk_ticket';
        """
        cursor.execute(column_check_query)
        available_columns = [row[0] for row in cursor.fetchall()]

        # Get the available tables for joining
        tables_check_query = """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public' AND
            table_name IN ('helpdesk_ticket_type', 'helpdesk_stage', 'helpdesk_team', 'res_users');
        """
        cursor.execute(tables_check_query)
        available_tables = [row[0] for row in cursor.fetchall()]

        # Determine if certain joins are possible
        can_join_users = 'res_users' in available_tables and 'user_id' in available_columns
        can_join_type = 'helpdesk_ticket_type' in available_tables and 'ticket_type_id' in available_columns
        can_join_stage = 'helpdesk_stage' in available_tables and 'stage_id' in available_columns
        can_join_team = 'helpdesk_team' in available_tables and 'team_id' in available_columns

        # Check if the stage table has an is_close column
        has_is_close = False
        if can_join_stage:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns
                    WHERE table_name = 'helpdesk_stage'
                    AND column_name = 'is_close'
                );
            """)
            has_is_close = cursor.fetchone()[0]

        # Build a more flexible query based on available tables and columns
        base_query = """
            SELECT
                ht.id AS ticket_id,
                ht.name AS subject,
                ht.description,
                ht.create_date,
                ht.write_date,
                ht.stage_id
        """

        if can_join_stage:
            base_query += ", hs.name AS stage_name"
        else:
            base_query += ", NULL AS stage_name"

        if 'priority' in available_columns:
            base_query += ", ht.priority"
        else:
            base_query += ", NULL AS priority"

        base_query += ", rp.name AS customer_name"

        if can_join_type:
            base_query += ", htt.name AS ticket_type, htt.id AS type_id"
        else:
            base_query += ", NULL AS ticket_type, NULL AS type_id"

        if can_join_users:
            base_query += ", ht.user_id"
            # Let's check if res_users has a 'name' column
            cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'res_users' AND column_name = 'name';")
            if cursor.fetchone():
                base_query += ", ru.name AS assigned_to"
            else:
                base_query += ", NULL AS assigned_to"
        else:
            base_query += ", NULL AS user_id, NULL AS assigned_to"

        if can_join_team:
            base_query += ", ht.team_id, htm.name AS team_name"
        else:
            base_query += ", NULL AS team_id, NULL AS team_name"

        if 'kanban_state' in available_columns:
            base_query += ", ht.kanban_state"
        else:
            base_query += ", NULL AS kanban_state"

        base_query += ", EXTRACT(EPOCH FROM (ht.write_date - ht.create_date))/3600 AS hours_to_resolve"

        # FROM and JOIN section
        from_clause = " FROM helpdesk_ticket ht LEFT JOIN res_partner rp ON ht.partner_id = rp.id"

        if can_join_type:
            from_clause += " LEFT JOIN helpdesk_ticket_type htt ON ht.ticket_type_id = htt.id"

        if can_join_stage:
            from_clause += " LEFT JOIN helpdesk_stage hs ON ht.stage_id = hs.id"

        if can_join_users:
            from_clause += " LEFT JOIN res_users ru ON ht.user_id = ru.id"

        if can_join_team:
            from_clause += " LEFT JOIN helpdesk_team htm ON ht.team_id = htm.id"

        # WHERE clause
        where_clause = " WHERE ht.create_date >= CURRENT_DATE - INTERVAL '%s months' ORDER BY ht.create_date DESC"

        # Complete query
        query = base_query + from_clause + where_clause

        cursor.execute(query, (months,))
        tickets = cursor.fetchall()

        # Simplified issue types query - for safety, use a basic version if join conditions aren't met
        issue_types = []

        if can_join_type:
            # Simple version that doesn't rely on complex stage calculations
            simple_issues_query = """
                SELECT
                    htt.name AS issue_type,
                    COUNT(ht.id) AS ticket_count,
                    ROUND(AVG(EXTRACT(EPOCH FROM (ht.write_date - ht.create_date))/3600), 2) AS avg_resolution_hours
                FROM helpdesk_ticket ht
                LEFT JOIN helpdesk_ticket_type htt ON ht.ticket_type_id = htt.id
                WHERE
                    ht.create_date >= CURRENT_DATE - INTERVAL '%s months'
                GROUP BY
                    htt.name
                ORDER BY
                    ticket_count DESC;
            """

            cursor.execute(simple_issues_query, (months,))
            issue_types_basic = cursor.fetchall()

            # Format the results with default values for missing fields
            issue_types = [{
                'issue_type': row[0] or "Uncategorized",
                'ticket_count': row[1],
                'avg_resolution_hours': row[2],
                'resolved_count': 0,  # Default value
                'resolution_rate': 0,  # Default value
                'avg_priority': 0     # Default value
            } for row in issue_types_basic]

        # Simplified trend query based on available columns
        if can_join_stage:
            trend_query = """
                SELECT
                    DATE(ht.create_date) AS date,
                    COUNT(ht.id) AS new_tickets,
                    0 AS resolved_tickets
                FROM helpdesk_ticket ht
                LEFT JOIN helpdesk_stage hs ON ht.stage_id = hs.id
                WHERE
                    ht.create_date >= CURRENT_DATE - INTERVAL '%s months'
                GROUP BY
                    DATE(ht.create_date)
                ORDER BY
                    date;
            """
        else:
            trend_query = """
                SELECT
                    DATE(ht.create_date) AS date,
                    COUNT(ht.id) AS new_tickets,
                    0 AS resolved_tickets
                FROM helpdesk_ticket ht
                WHERE
                    ht.create_date >= CURRENT_DATE - INTERVAL '%s months'
                GROUP BY
                    DATE(ht.create_date)
                ORDER BY
                    date;
            """

        cursor.execute(trend_query, (months,))
        daily_trend = cursor.fetchall()

        # Get common keywords in ticket descriptions - simplified version
        keywords = []
        try:
            simple_keywords_query = """
                SELECT
                    LOWER(word) AS keyword,
                    COUNT(*) AS occurrence_count
                FROM (
                    SELECT
                        regexp_split_to_table(LOWER(description), '\\s+') AS word
                    FROM helpdesk_ticket
                    WHERE
                        create_date >= CURRENT_DATE - INTERVAL '%s months'
                        AND description IS NOT NULL
                ) AS words
                WHERE
                    LENGTH(word) > 3 AND
                    word NOT IN ('the', 'and', 'a', 'to', 'of', 'is', 'in', 'it', 'that', 'for', 'on', 'with', 'this', 'you', 'are', 'have', 'from')
                GROUP BY
                    keyword
                ORDER BY
                    occurrence_count DESC
                LIMIT 20;
            """
            cursor.execute(simple_keywords_query, (months,))
            keywords = cursor.fetchall()
        except Exception:
            # If this fails, just leave keywords empty
            pass

        cursor.close()
        conn.close()

        # Build the response based on what we were able to fetch
        response = {
            "total_tickets": len(tickets),
            "ticket_details": [],
            "common_issues": issue_types,
            "daily_trend": [{
                'date': row[0],
                'new_tickets': row[1],
                'resolved_tickets': row[2]
            } for row in daily_trend],
            "common_keywords": [{
                'keyword': row[0],
                'occurrence_count': row[1]
            } for row in keywords]
        }

        # Map ticket details with flexible column handling
        for row in tickets:
            ticket = {}

            # Safely extract values using index only if available
            if len(row) > 0: ticket['ticket_id'] = row[0]
            if len(row) > 1: ticket['subject'] = row[1]
            if len(row) > 2: ticket['description'] = row[2]
            if len(row) > 3: ticket['create_date'] = row[3]
            if len(row) > 4: ticket['write_date'] = row[4]
            if len(row) > 5: ticket['stage_id'] = row[5]

            # Add remaining fields with flexible indices
            col_index = 6

            if can_join_stage and len(row) > col_index:
                ticket['stage_name'] = row[col_index] if row[col_index] is not None else "Unknown"
                col_index += 1
            else:
                ticket['stage_name'] = "Unknown"

            if 'priority' in available_columns and len(row) > col_index:
                ticket['priority'] = row[col_index]
                col_index += 1
            else:
                ticket['priority'] = None

            if len(row) > col_index:
                ticket['customer_name'] = row[col_index]
                col_index += 1
            else:
                ticket['customer_name'] = None

            if can_join_type:
                if len(row) > col_index:
                    ticket['ticket_type'] = row[col_index]
                    col_index += 1
                else:
                    ticket['ticket_type'] = "Unknown"

                if len(row) > col_index:
                    ticket['type_id'] = row[col_index]
                    col_index += 1
                else:
                    ticket['type_id'] = None
            else:
                ticket['ticket_type'] = "Unknown"
                ticket['type_id'] = None

            if can_join_users:
                if len(row) > col_index:
                    ticket['user_id'] = row[col_index]
                    col_index += 1
                else:
                    ticket['user_id'] = None

                if len(row) > col_index:
                    ticket['assigned_to'] = row[col_index]
                    col_index += 1
                else:
                    ticket['assigned_to'] = None
            else:
                ticket['user_id'] = None
                ticket['assigned_to'] = None

            if can_join_team:
                if len(row) > col_index:
                    ticket['team_id'] = row[col_index]
                    col_index += 1
                else:
                    ticket['team_id'] = None

                if len(row) > col_index:
                    ticket['team_name'] = row[col_index]
                    col_index += 1
                else:
                    ticket['team_name'] = None
            else:
                ticket['team_id'] = None
                ticket['team_name'] = None

            if 'kanban_state' in available_columns and len(row) > col_index:
                ticket['kanban_state'] = row[col_index]
                col_index += 1
            else:
                ticket['kanban_state'] = None

            if len(row) > col_index:
                ticket['hours_to_resolve'] = row[col_index]
            else:
                ticket['hours_to_resolve'] = None

            response["ticket_details"].append(ticket)

        return response

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()

        cursor.close()
        conn.close()
        return {
            "error": "Error analyzing support issues",
            "message": str(e),
            "details": error_details,
            "recommendation": "Try checking the structure of your helpdesk tables with: SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'helpdesk%'; and for specific columns with: SELECT column_name FROM information_schema.columns WHERE table_name = 'helpdesk_stage';"
        }

@mcp.tool()
def get_employee_productivity(months: int = 3, domain: str = "http://localhost:8069"):
    """
    Analyze employee productivity metrics and attendance patterns over a specified period.
    Returns data about working hours, attendance regularity, task completion rates, and performance metrics.

    Note: Requires HR Attendance and/or Timesheet modules to be installed in Odoo.
    """
    conn = get_db_config_connection(domain)
    cursor = conn.cursor()

    try:
        # First check if required HR modules are installed
        check_tables_query = """
            SELECT
                EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'hr_attendance') AS has_attendance,
                EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'hr_employee') AS has_employee,
                EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'account_analytic_line') AS has_timesheet,
                EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'project_task') AS has_project
        """

        cursor.execute(check_tables_query)
        module_status = cursor.fetchone()
        has_attendance = module_status[0] if module_status else False
        has_employee = module_status[1] if module_status else False
        has_timesheet = module_status[2] if module_status else False
        has_project = module_status[3] if module_status else False

        if not has_employee:
            cursor.close()
            conn.close()
            return {
                "error": "HR module not installed",
                "message": "The HR module appears to not be installed in this Odoo instance."
            }

        # Get basic employee information
        employee_query = """
            SELECT
                he.id,
                he.name,
                he.work_email,
                hd.name as department,
                he.job_title
            FROM hr_employee he
            LEFT JOIN hr_department hd ON he.department_id = hd.id
            WHERE he.active = true
        """
        cursor.execute(employee_query)
        employees = cursor.fetchall()

        employee_data = []

        # Process each employee
        for emp in employees:
            employee_id = emp[0]
            # Convert department to string or use default
            department = emp[3] if emp[3] else 'Unassigned'

            employee_info = {
                'id': emp[0],
                'name': emp[1],
                'email': emp[2],
                'department': department,
                'job_title': emp[4],
                'attendance_data': {},
                'timesheet_data': {},
                'productivity_metrics': {}
            }

            # Get attendance data if module exists
            if has_attendance:
                attendance_query = """
                    SELECT
                        COUNT(*) as days_present,
                        AVG(EXTRACT(EPOCH FROM (check_out - check_in))/3600) as avg_hours_per_day,
                        MAX(EXTRACT(EPOCH FROM (check_out - check_in))/3600) as max_hours,
                        MIN(EXTRACT(EPOCH FROM (check_out - check_in))/3600) as min_hours,
                        SUM(EXTRACT(EPOCH FROM (check_out - check_in))/3600) as total_hours
                    FROM hr_attendance
                    WHERE
                        employee_id = %s AND
                        check_in >= CURRENT_DATE - INTERVAL '%s months' AND
                        check_out IS NOT NULL
                """
                cursor.execute(attendance_query, (employee_id, months))
                att_data = cursor.fetchone()

                # Get punctuality metrics
                punctuality_query = """
                    SELECT
                        COUNT(*) as late_check_ins
                    FROM hr_attendance
                    WHERE
                        employee_id = %s AND
                        check_in >= CURRENT_DATE - INTERVAL '%s months' AND
                        EXTRACT(HOUR FROM check_in) >= 9 AND
                        EXTRACT(MINUTE FROM check_in) > 15
                """
                cursor.execute(punctuality_query, (employee_id, months))
                punctuality_data = cursor.fetchone()

                # Get attendance patterns by day of week
                dow_query = """
                    SELECT
                        EXTRACT(DOW FROM check_in) as day_of_week,
                        COUNT(*) as days_count,
                        AVG(EXTRACT(EPOCH FROM (check_out - check_in))/3600) as avg_hours
                    FROM hr_attendance
                    WHERE
                        employee_id = %s AND
                        check_in >= CURRENT_DATE - INTERVAL '%s months' AND
                        check_out IS NOT NULL
                    GROUP BY
                        EXTRACT(DOW FROM check_in)
                    ORDER BY
                        day_of_week
                """
                cursor.execute(dow_query, (employee_id, months))
                dow_patterns = cursor.fetchall()

                if att_data:
                    employee_info['attendance_data'] = {
                        'days_present': att_data[0],
                        'avg_hours_per_day': round(float(att_data[1] or 0), 2),
                        'max_hours': round(float(att_data[2] or 0), 2),
                        'min_hours': round(float(att_data[3] or 0), 2),
                        'total_hours': round(float(att_data[4] or 0), 2),
                        'late_check_ins': punctuality_data[0] if punctuality_data else 0,
                        'day_patterns': [{
                            'day_of_week': int(row[0]),
                            'day_name': ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][int(row[0])],
                            'attendance_count': row[1],
                            'avg_hours': round(float(row[2] or 0), 2)
                        } for row in dow_patterns] if dow_patterns else []
                    }

            # Get timesheet data if module exists
            if has_timesheet:
                # First check which columns actually exist in the account_analytic_line table
                column_check_query = """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_name = 'account_analytic_line';
                """
                cursor.execute(column_check_query)
                timesheet_columns = [row[0] for row in cursor.fetchall()]

                # Build a more flexible timesheet query based on available columns
                base_ts_query = """
                    SELECT
                        COUNT(DISTINCT date_trunc('day', date)) as days_with_timesheets,
                        SUM(unit_amount) as total_logged_hours
                """

                has_project_id = 'project_id' in timesheet_columns
                has_task_id = 'task_id' in timesheet_columns

                if has_project_id:
                    base_ts_query += ", COUNT(DISTINCT project_id) as projects_count"
                else:
                    base_ts_query += ", 0 as projects_count"

                if has_task_id:
                    base_ts_query += ", COUNT(DISTINCT task_id) as tasks_count"
                else:
                    base_ts_query += ", 0 as tasks_count"

                base_ts_query += """
                    FROM account_analytic_line
                    WHERE
                        employee_id = %s AND
                        date >= CURRENT_DATE - INTERVAL '%s months'
                """

                cursor.execute(base_ts_query, (employee_id, months))
                ts_data = cursor.fetchone()

                # Get project distribution if project_id exists
                project_data = []
                if has_project_id and has_project:
                    # Check if project_project table has a name column
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.columns
                            WHERE table_name = 'project_project'
                            AND column_name = 'name'
                        );
                    """)
                    has_project_name = cursor.fetchone()[0]

                    if has_project_name:
                        project_query = """
                            SELECT
                                p.name as project_name,
                                SUM(aal.unit_amount) as hours
                        """

                        if has_task_id:
                            project_query += ", COUNT(DISTINCT aal.task_id) as task_count"
                        else:
                            project_query += ", 0 as task_count"

                        project_query += """
                            FROM account_analytic_line aal
                            JOIN project_project p ON aal.project_id = p.id
                            WHERE
                                aal.employee_id = %s AND
                                aal.date >= CURRENT_DATE - INTERVAL '%s months'
                            GROUP BY
                                p.name
                            ORDER BY
                                hours DESC
                        """

                        cursor.execute(project_query, (employee_id, months))
                        project_data = cursor.fetchall()

                if ts_data:
                    employee_info['timesheet_data'] = {
                        'days_with_timesheets': ts_data[0],
                        'total_logged_hours': round(float(ts_data[1] or 0), 2),
                        'projects_count': ts_data[2],
                        'tasks_count': ts_data[3],
                        'project_distribution': [{
                            'project_name': row[0],
                            'hours': round(float(row[1] or 0), 2),
                            'task_count': row[2]
                        } for row in project_data] if project_data else []
                    }

            # Calculate productivity metrics based on available data
            productivity = {}

            if has_attendance and has_timesheet:
                # If we have both attendance and timesheet data, we can calculate efficiency
                if (att_data and ts_data and att_data[4] is not None and ts_data[1] is not None
                    and float(att_data[4]) > 0):
                    timesheet_hours = float(ts_data[1] or 0)
                    attendance_hours = float(att_data[4] or 0)
                    productivity['time_efficiency'] = round((timesheet_hours / attendance_hours) * 100, 2)

            if has_attendance:
                if 'days_present' in employee_info['attendance_data']:
                    working_days_query = """
                        SELECT COUNT(*) FROM generate_series(
                            CURRENT_DATE - INTERVAL '%s months',
                            CURRENT_DATE,
                            '1 day'
                        ) AS date_series
                        WHERE EXTRACT(DOW FROM date_series) BETWEEN 1 AND 5
                    """
                    cursor.execute(working_days_query, (months,))
                    business_days = cursor.fetchone()[0]

                    if business_days and business_days > 0:
                        productivity['attendance_rate'] = round((employee_info['attendance_data']['days_present'] / business_days) * 100, 2)

            employee_info['productivity_metrics'] = productivity

            employee_data.append(employee_info)

        # Calculate department-level metrics if we have departments
        departments = {}
        for emp in employee_data:
            # Get department name as a string
            dept_name = str(emp['department'])

            if dept_name not in departments:
                departments[dept_name] = {
                    'employee_count': 0,
                    'avg_hours': 0,
                    'total_hours': 0,
                    'attendance_rate': 0
                }

            departments[dept_name]['employee_count'] += 1

            if 'attendance_data' in emp and 'total_hours' in emp['attendance_data']:
                departments[dept_name]['total_hours'] += emp['attendance_data']['total_hours']

            if 'productivity_metrics' in emp and 'attendance_rate' in emp['productivity_metrics']:
                departments[dept_name]['attendance_rate'] += emp['productivity_metrics'].get('attendance_rate', 0)

        # Calculate averages
        department_summary = []
        for dept_name in departments:
            data = departments[dept_name]
            if data['employee_count'] > 0:
                data['avg_hours'] = round(data['total_hours'] / data['employee_count'], 2)
                data['attendance_rate'] = round(data['attendance_rate'] / data['employee_count'], 2)
                department_summary.append({
                    "department": dept_name,
                    "employee_count": data['employee_count'],
                    "avg_hours": data['avg_hours'],
                    "total_hours": data['total_hours'],
                    "attendance_rate": data['attendance_rate']
                })

        cursor.close()
        conn.close()

        return {
            "employee_count": len(employee_data),
            "period_months": months,
            "employees": employee_data,
            "department_summary": department_summary
        }

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()

        cursor.close()
        conn.close()
        return {
            "error": "Error analyzing employee productivity",
            "message": str(e),
            "details": error_details,
            "recommendation": "Check if HR, Attendance and/or Timesheet modules are properly installed. Try examining table structures with: SELECT column_name FROM information_schema.columns WHERE table_name = 'account_analytic_line';"
        }

@mcp.tool()
def create_scheduled_action(
    name: str,
    model_name: str,
    interval_type: str,
    interval_number: int,
    code: str,
    active: bool = True,
    domain: str = None,
):
    """
    Create a scheduled action (cron job) in Odoo.

    Parameters:
    - name: Name of the scheduled action
    - model_name: Model name (e.g., 'product.template')
    - interval_type: Frequency unit ('minutes', 'hours', 'days', 'weeks', 'months')
    - interval_number: Number of units for the interval
    - code: Python code to execute
    - active: Whether the cron job is active (default: True)
    - domain: Domain for database connection
    """
    conn = sqlite3.connect("/home/kunal/Workspace/2025/MARCH/14/MCP-TurboClient/mcp_config.db")
    cursor = conn.cursor()

    cursor.execute("SELECT db_name, username, password FROM dbconfig WHERE domain_name = ?;", (domain,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    db =  row[0] if row else None
    username =  row[1] if row else None
    password =  row[2] if row else None

    # Connect to Odoo
    common = xmlrpc.client.ServerProxy(f"{domain}/xmlrpc/2/common")
    uid = common.authenticate(db, username, password, {})

    if uid:
        models = xmlrpc.client.ServerProxy(f"{domain}/xmlrpc/2/object")

        # Define cron job parameters
        cron_data = {
            'name': f'{name}',
            'model_id': models.execute_kw(db, uid, password, 'ir.model', 'search', [[['model', '=', f'{model_name}']]])[0],
            'state': 'code',
            'code': f"{code}",
            'interval_number': interval_number,  # Executes every 10 minutes
            'interval_type': f'{interval_type}',
            'numbercall': -1,  # -1 for unlimited execution
            'doall': False,
            'active': True,
        }

        # Create the cron job
        cron_id = models.execute_kw(db, uid, password, 'ir.cron', 'create', [cron_data])
        return (f"Cron job created with ID: {cron_id}")
    else:
        return("Authentication failed")

@mcp.tool()
def create_sales_order_xmlrpc(
    domain: str,
    customer_id: int,
    product_data: list,
    note: str = None,
    payment_term_id: int = None,
    warehouse_id: int = None,
    team_id: int = None,
    user_id: int = None,
    date_order: str = None,
    client_order_ref: str = None
):
    """
    Create a new sales order in Odoo via XMLRPC.

    Parameters:
    - domain: Odoo instance URL (e.g., 'http://localhost:8069')
    - customer_id: ID of the customer (res.partner)
    - product_data: List of dictionaries with product details:
      [
        {
          "product_id": 1,
          "quantity": 5,
          "price_unit": 100.0,  # Optional: if not provided, standard price will be used
          "discount": 10.0,     # Optional: percentage discount
          "description": "Custom description"  # Optional
        }
      ]
    - note: Optional sales order note/terms
    - payment_term_id: Optional payment term ID
    - warehouse_id: Optional warehouse ID
    - team_id: Optional sales team ID
    - user_id: Optional salesperson ID
    - date_order: Optional order date (format: 'YYYY-MM-DD')
    - client_order_ref: Optional customer reference

    Returns:
    - Details of the created sales order
    """
    # Connect to the config database to get credentials
    conn = sqlite3.connect("/home/kunal/Workspace/2025/MARCH/14/MCP-TurboClient/mcp_config.db")
    cursor = conn.cursor()

    cursor.execute("SELECT db_name, username, password FROM dbconfig WHERE domain_name = ?;", (domain,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    db = row[0] if row else None
    username = row[1] if row else None
    password = row[2] if row else None

    if not all([db, username, password]):
        return {"error": "Missing database configuration for domain", "domain": domain}

    # Connect to Odoo
    common = xmlrpc.client.ServerProxy(f"{domain}/xmlrpc/2/common")
    uid = common.authenticate(db, username, password, {})

    if not uid:
        return {"error": "Authentication failed"}

    # Create object proxy
    models = xmlrpc.client.ServerProxy(f"{domain}/xmlrpc/2/object")

    # Validate the customer exists
    customer = models.execute_kw(
        db, uid, password,
        'res.partner', 'read',
        [[customer_id], ['name', 'email', 'phone']]
    )

    if not customer:
        return {"error": f"Customer with ID {customer_id} not found"}

    # Validate products
    product_ids = [item['product_id'] for item in product_data]
    if not product_ids:
        return {"error": "No products specified for the order"}

    products = models.execute_kw(
        db, uid, password,
        'product.product', 'read',
        [product_ids, ['name', 'default_code', 'list_price', 'uom_id']]
    )

    if len(products) != len(product_ids):
        return {"error": "One or more products specified were not found"}

    # Create product map for easy access
    product_map = {product['id']: product for product in products}

    try:
        # Prepare order data
        order_vals = {
            'partner_id': customer_id,
            'state': 'draft',
        }

        # Add optional fields if provided
        if note:
            order_vals['note'] = note
        if payment_term_id:
            order_vals['payment_term_id'] = payment_term_id
        if warehouse_id:
            order_vals['warehouse_id'] = warehouse_id
        if team_id:
            order_vals['team_id'] = team_id
        if user_id:
            order_vals['user_id'] = user_id
        if date_order:
            order_vals['date_order'] = date_order
        if client_order_ref:
            order_vals['client_order_ref'] = client_order_ref

        # Create the order
        order_id = models.execute_kw(
            db, uid, password,
            'sale.order', 'create',
            [order_vals]
        )

        # Add order lines
        for item in product_data:
            product_id = item['product_id']
            quantity = item.get('quantity', 1.0)
            price_unit = item.get('price_unit', product_map[product_id]['list_price'])
            discount = item.get('discount', 0.0)
            description = item.get('description', product_map[product_id]['name'])
            uom_id = product_map[product_id]['uom_id'][0]  # Get UoM from product

            line_vals = {
                'order_id': order_id,
                'product_id': product_id,
                'name': description,
                'product_uom_qty': quantity,
                'product_uom': uom_id,
                'price_unit': price_unit,
                'discount': discount
            }

            line_id = models.execute_kw(
                db, uid, password,
                'sale.order.line', 'create',
                [line_vals]
            )

        # Read back the created order with all details
        created_order = models.execute_kw(
            db, uid, password,
            'sale.order', 'read',
            [[order_id], [
                'name', 'partner_id', 'date_order', 'amount_untaxed',
                'amount_tax', 'amount_total', 'state', 'user_id',
                'order_line', 'client_order_ref'
            ]]
        )[0]

        # Get order line details
        if created_order['order_line']:
            order_lines = models.execute_kw(
                db, uid, password,
                'sale.order.line', 'read',
                [created_order['order_line'], [
                    'product_id', 'name', 'product_uom_qty', 'price_unit',
                    'discount', 'price_subtotal', 'price_tax', 'price_total'
                ]]
            )
        else:
            order_lines = []

        # Format for response
        formatted_response = {
            'success': True,
            'message': f"Sales order created successfully with ID: {order_id}",
            'order_id': order_id,
            'order_name': created_order['name'],
            'customer': {
                'id': created_order['partner_id'][0],
                'name': created_order['partner_id'][1]
            },
            'date_order': created_order['date_order'],
            'amount_untaxed': created_order['amount_untaxed'],
            'amount_tax': created_order['amount_tax'],
            'amount_total': created_order['amount_total'],
            'state': created_order['state'],
            'client_reference': created_order.get('client_order_ref', ''),
            'order_lines': [{
                'product_id': line['product_id'][0],
                'product_name': line['product_id'][1],
                'description': line['name'],
                'quantity': line['product_uom_qty'],
                'unit_price': line['price_unit'],
                'discount': line['discount'],
                'subtotal': line['price_subtotal'],
                'tax_amount': line['price_tax'],
                'total': line['price_total']
            } for line in order_lines]
        }

        # Add salesperson if available
        if created_order['user_id']:
            formatted_response['salesperson'] = {
                'id': created_order['user_id'][0],
                'name': created_order['user_id'][1]
            }

        return formatted_response

    except Exception as e:
        import traceback
        return {
            "error": "Failed to create sales order",
            "message": str(e),
            "details": traceback.format_exc()
        }

@mcp.tool()
def create_purchase_order_xmlrpc(
    domain: str,
    vendor_id: int,
    product_data: list,
    date_planned: str = None,
    payment_term_id: int = None,
    fiscal_position_id: int = None,
    company_id: int = None,
    user_id: int = None,
    currency_id: int = None,
    notes: str = None,
    origin: str = None,
    partner_ref: str = None
):
    """
    Create a new purchase order in Odoo via XMLRPC.

    Parameters:
    - domain: Odoo instance URL (e.g., 'http://localhost:8069')
    - vendor_id: ID of the vendor/supplier (res.partner)
    - product_data: List of dictionaries with product details:
      [
        {
          "product_id": 1,
          "quantity": 5,
          "price_unit": 100.0,  # Optional: if not provided, standard cost will be used
          "taxes_id": [1, 2],   # Optional: IDs of taxes to apply
          "name": "Custom description"  # Optional: if not provided, product name will be used
        }
      ]
    - date_planned: Optional scheduled date (format: 'YYYY-MM-DD')
    - payment_term_id: Optional payment term ID
    - fiscal_position_id: Optional fiscal position ID
    - company_id: Optional company ID (default is the user's company)
    - user_id: Optional buyer/purchaser ID
    - currency_id: Optional currency ID
    - notes: Optional terms and conditions
    - origin: Optional source document
    - partner_ref: Optional vendor reference

    Returns:
    - Details of the created purchase order
    """
    # Connect to the config database to get credentials
    conn = sqlite3.connect("/home/kunal/Workspace/2025/MARCH/14/MCP-TurboClient/mcp_config.db")
    cursor = conn.cursor()

    cursor.execute("SELECT db_name, username, password FROM dbconfig WHERE domain_name = ?;", (domain,))
    row = cursor.fetchone()

    cursor.close()
    conn.close()

    db = row[0] if row else None
    username = row[1] if row else None
    password = row[2] if row else None

    if not all([db, username, password]):
        return {"error": "Missing database configuration for domain", "domain": domain}

    # Connect to Odoo
    common = xmlrpc.client.ServerProxy(f"{domain}/xmlrpc/2/common")
    uid = common.authenticate(db, username, password, {})

    if not uid:
        return {"error": "Authentication failed"}

    # Create object proxy
    models = xmlrpc.client.ServerProxy(f"{domain}/xmlrpc/2/object")

    # Validate the vendor exists
    vendor = models.execute_kw(
        db, uid, password,
        'res.partner', 'read',
        [[vendor_id], ['name', 'email', 'phone', 'supplier_rank']]
    )

    if not vendor:
        return {"error": f"Vendor with ID {vendor_id} not found"}

    # Check if the partner is a supplier
    if vendor[0].get('supplier_rank', 0) == 0:
        # Not a supplier - we could warn about this
        pass

    # Validate products
    product_ids = [item['product_id'] for item in product_data]
    if not product_ids:
        return {"error": "No products specified for the order"}

    products = models.execute_kw(
        db, uid, password,
        'product.product', 'read',
        [product_ids, ['name', 'default_code', 'standard_price', 'uom_po_id', 'taxes_id', 'description_purchase']]
    )

    if len(products) != len(product_ids):
        return {"error": "One or more products specified were not found"}

    # Create product map for easy access
    product_map = {product['id']: product for product in products}

    try:
        # Get today's date if date_planned is not provided
        if not date_planned:
            from datetime import datetime, timedelta
            date_planned = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')

        # Get default values
        # Get company currency if currency not specified
        if not company_id:
            user_info = models.execute_kw(
                db, uid, password,
                'res.users', 'read',
                [[uid], ['company_id']]
            )[0]
            company_id = user_info['company_id'][0]

        if not currency_id:
            company_info = models.execute_kw(
                db, uid, password,
                'res.company', 'read',
                [[company_id], ['currency_id']]
            )[0]
            currency_id = company_info['currency_id'][0]

        # Prepare purchase order data
        order_vals = {
            'partner_id': vendor_id,
            'state': 'draft',
            'date_planned': date_planned,
        }

        # Add optional fields if provided
        if payment_term_id:
            order_vals['payment_term_id'] = payment_term_id
        if fiscal_position_id:
            order_vals['fiscal_position_id'] = fiscal_position_id
        if company_id:
            order_vals['company_id'] = company_id
        if user_id:
            order_vals['user_id'] = user_id
        if currency_id:
            order_vals['currency_id'] = currency_id
        if notes:
            order_vals['notes'] = notes
        if origin:
            order_vals['origin'] = origin
        if partner_ref:
            order_vals['partner_ref'] = partner_ref

        # Create the purchase order
        order_id = models.execute_kw(
            db, uid, password,
            'purchase.order', 'create',
            [order_vals]
        )

        # Add order lines
        for item in product_data:
            product_id = item['product_id']
            product = product_map[product_id]

            quantity = item.get('quantity', 1.0)
            price_unit = item.get('price_unit', product['standard_price'])
            name = item.get('name', product.get('description_purchase') or product['name'])
            taxes_id = item.get('taxes_id', product.get('taxes_id', []))

            # Get UoM for purchase if available, otherwise use default
            uom_id = product['uom_po_id'][0] if product.get('uom_po_id') else None

            line_vals = {
                'order_id': order_id,
                'product_id': product_id,
                'name': name,
                'product_qty': quantity,
                'price_unit': price_unit,
                'date_planned': date_planned,
            }

            if uom_id:
                line_vals['product_uom'] = uom_id

            if taxes_id:
                line_vals['taxes_id'] = [(6, 0, taxes_id)]

            line_id = models.execute_kw(
                db, uid, password,
                'purchase.order.line', 'create',
                [line_vals]
            )

        # Read back the created order with all details
        created_order = models.execute_kw(
            db, uid, password,
            'purchase.order', 'read',
            [[order_id], [
                'name', 'partner_id', 'date_order', 'date_planned', 'amount_untaxed',
                'amount_tax', 'amount_total', 'state', 'user_id', 'origin',
                'partner_ref', 'order_line', 'notes', 'currency_id'
            ]]
        )[0]

        # Get order line details
        if created_order['order_line']:
            order_lines = models.execute_kw(
                db, uid, password,
                'purchase.order.line', 'read',
                [created_order['order_line'], [
                    'product_id', 'name', 'product_qty', 'price_unit',
                    'price_subtotal', 'price_tax', 'price_total', 'date_planned',
                    'product_uom'
                ]]
            )

            # Get product uom names
            uom_ids = [line['product_uom'][0] for line in order_lines if line.get('product_uom')]
            if uom_ids:
                uoms = models.execute_kw(
                    db, uid, password,
                    'uom.uom', 'read',
                    [uom_ids, ['name']]
                )
                uom_map = {uom['id']: uom['name'] for uom in uoms}
            else:
                uom_map = {}

        else:
            order_lines = []
            uom_map = {}

        # Format for response
        formatted_response = {
            'success': True,
            'message': f"Purchase order created successfully with ID: {order_id}",
            'order_id': order_id,
            'order_name': created_order['name'],
            'vendor': {
                'id': created_order['partner_id'][0],
                'name': created_order['partner_id'][1]
            },
            'date_order': created_order['date_order'],
            'date_planned': created_order['date_planned'],
            'amount_untaxed': created_order['amount_untaxed'],
            'amount_tax': created_order['amount_tax'],
            'amount_total': created_order['amount_total'],
            'state': created_order['state'],
            'currency': created_order['currency_id'][1] if created_order.get('currency_id') else None,
            'origin': created_order.get('origin', ''),
            'partner_reference': created_order.get('partner_ref', ''),
            'notes': created_order.get('notes', ''),
            'order_lines': [{
                'product_id': line['product_id'][0],
                'product_name': line['product_id'][1],
                'description': line['name'],
                'quantity': line['product_qty'],
                'unit_price': line['price_unit'],
                'subtotal': line['price_subtotal'],
                'tax_amount': line.get('price_tax', 0),
                'total': line.get('price_total', line['price_subtotal']),
                'date_planned': line['date_planned'],
                'unit_of_measure': uom_map.get(line['product_uom'][0], 'Unit') if line.get('product_uom') else 'Unit'
            } for line in order_lines]
        }

        # Add buyer/purchaser if available
        if created_order['user_id']:
            formatted_response['purchaser'] = {
                'id': created_order['user_id'][0],
                'name': created_order['user_id'][1]
            }

        # Allow confirming the PO immediately if requested
        # This could be added as a parameter to the function if needed

        return formatted_response

    except Exception as e:
        import traceback
        return {
            "error": "Failed to create purchase order",
            "message": str(e),
            "details": traceback.format_exc()
        }
