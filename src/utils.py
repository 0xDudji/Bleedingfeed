
import json
import os

# Path to channel_routes.json one directory above src
channel_routes_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "channel_routes.json")

# Function to open and read JSON files
def read_json_file(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)
    
def write_json_file(file_path, data, replace=False):
    if replace:
        # Overwrite the file with only the new data
        with open(file_path, 'w') as file:
            json.dump(data, file, indent=4)
    else:
        # Read existing data first
        try:
            with open(file_path, 'r') as file:
                existing_data = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            existing_data = {}
        # Merge new data with existing data
        existing_data.update(data)
        # Write the complete updated data back
        with open(file_path, 'w') as file:
            json.dump(existing_data, file, indent=4)

def reset_json_file(file_path):
    with open(file_path, 'w') as file:
        file.write('{}')

# Channel routing helper functions
def load_channel_routes():
    """Load channel routes from channel_routes.json"""
    try:
        return read_json_file(channel_routes_file)
    except FileNotFoundError:
        return {}

def save_channel_routes(routes, replace=False):
    """Save channel routes to channel_routes.json"""
    try:
        print(f"[save_channel_routes] Saving routes: {routes} to {channel_routes_file} (replace={replace})")
        write_json_file(channel_routes_file, routes, replace=replace)
    except Exception as e:
        print(f"[save_channel_routes] Error: {e}")

def get_channel_for_category(category):
    """Get the Discord channel ID for a specific category"""
    routes = load_channel_routes()
    return routes.get(category, None)

def set_channel_route(category, channel_id):
    """Set a channel route for a specific category"""
    try:
        print(f"[set_channel_route] Setting {category} to channel {channel_id}")
        routes = load_channel_routes()
        print(f"[set_channel_route] Loaded routes before update: {routes}")
        routes[category] = str(channel_id)  # Store as string for JSON compatibility
        save_channel_routes(routes)
        print(f"[set_channel_route] Routes after update: {routes}")
    except Exception as e:
        print(f"[set_channel_route] Error: {e}")

def clear_all_routes():
    """Clear all channel routes"""
    print(f"[clear_all_routes] Clearing all routes in {channel_routes_file}")
    save_channel_routes({}, replace=True)
    # Debug: reload and print to verify
    routes = load_channel_routes()
    print(f"[clear_all_routes] Routes after clearing: {routes}")
