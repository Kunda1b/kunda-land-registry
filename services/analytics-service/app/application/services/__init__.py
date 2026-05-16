# Analytics service stubs


def get_system_stats():
    return {'total_parcels': 0, 'total_transactions': 0, 'total_users': 0}

def get_system_metrics():
    return {'uptime': '0s', 'requests_per_minute': 0}

def get_data_quality_report():
    return {'completeness': 0.0, 'validity': 0.0, 'consistency': 0.0}
