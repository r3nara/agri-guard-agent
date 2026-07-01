# mcp_server.py
import os
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP for our AgriGuard project
mcp = FastMCP("AgriGuard-Data-Bridge")

# --- MOCK AGRICULTURAL DATABASE ---
# In a full production app, this would query a real secure DB or API.
REGION_SOIL_DATA = {
    "zone-alpha": {"soil_moisture": "18%", "nitrogen": "low", "ph_level": 5.5, "recommendation": "Add lime to raise pH and apply nitrogen-rich organic compost."},
    "zone-beta": {"soil_moisture": "28%", "nitrogen": "optimal", "ph_level": 6.5, "recommendation": "Soil metrics are healthy. Standard irrigation scheduling recommended."},
    "zone-gamma": {"soil_moisture": "12%", "nitrogen": "optimal", "ph_level": 6.2, "recommendation": "Critical low moisture! Trigger immediate drip-irrigation cycle."}
}

DISEASE_REGISTRY = {
    "yellow spots": "Possible Downy Mildew outbreak detected in nearby sectors. Suggest copper-based organic fungicide.",
    "wilted leaves": "Likely bacterial wilt or root dehydration. Check soil irrigation logs immediately.",
    "white powder": "Powdery Mildew indicators present. Ensure proper spacing for airflow; apply neem oil if spreading."
}

# --- MCP TOOLS ---

@mcp.tool()
def get_soil_metrics(region_id: str) -> dict:
    """Fetches real-time sensor array data (moisture, N-P-K, pH) for a given agricultural zone."""
    normalized_zone = region_id.lower().strip()
    if normalized_zone in REGION_SOIL_DATA:
        return {
            "status": "success",
            "data": REGION_SOIL_DATA[normalized_zone]
        }
    return {
        "status": "error",
        "message": f"Zone '{region_id}' not found. Available zones: zone-alpha, zone-beta, zone-gamma."
    }

@mcp.tool()
def query_disease_registry(symptom_description: str) -> str:
    """Matches leaf/crop visual symptom descriptions against the localized community pest catalog."""
    normalized_symptom = symptom_description.lower()
    
    # Simple keyword match strategy for local lookups
    for key, treatment in DISEASE_REGISTRY.items():
        if key in normalized_symptom:
            return f"Match found: {treatment}"
            
    return "No exact matching epidemic identified in your immediate region. Advise manual inspection by a local extension officer."

if __name__ == "__main__":
    # Run the MCP server over standard input/output (stdio) streams
    mcp.run()