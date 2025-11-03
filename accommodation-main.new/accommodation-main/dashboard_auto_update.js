// ========================================================
// AUTO-UPDATE DASHBOARD CODE
// Add this to your existing dashboard
// ========================================================

// Configuration
const API_URL = 'http://192.168.137.12:5000';

// Get room occupancy and update your dashboard
async function updateRoomStatus(roomId) {
    try {
        const response = await fetch(`${API_URL}/api/room/${roomId}/status`);
        const data = await response.json();
        
        console.log('Room Status:', data);
        
        // UPDATE YOUR DASHBOARD ELEMENTS HERE
        // Replace these IDs with your actual element IDs
        
        // Update occupancy count
        const occupancyElement = document.getElementById('occupancy-count');
        if (occupancyElement) {
            occupancyElement.textContent = data.occupancy || 0;
        }
        
        // Update room status
        const statusElement = document.getElementById('room-status');
        if (statusElement) {
            statusElement.textContent = data.status || 'UNKNOWN';
            statusElement.className = data.status === 'OCCUPIED' ? 'status-occupied' : 'status-vacant';
        }
        
        // Update last update time
        const lastUpdateElement = document.getElementById('last-update');
        if (lastUpdateElement && data.last_update) {
            const date = new Date(data.last_update);
            lastUpdateElement.textContent = date.toLocaleString();
        }
        
        return data;
        
    } catch (error) {
        console.error('Error fetching room status:', error);
        return null;
    }
}

// Auto-update every 3 seconds
function startAutoUpdate(roomId) {
    // Initial update
    updateRoomStatus(roomId);
    
    // Update every 3 seconds
    setInterval(() => {
        updateRoomStatus(roomId);
    }, 3000);
    
    console.log('Auto-update started for room:', roomId);
}

// Call this when your page loads
document.addEventListener('DOMContentLoaded', () => {
    startAutoUpdate('room_1');  // Change to your room ID
});

// ========================================================
// SIMPLE EXAMPLE - Copy this HTML to your dashboard
// ========================================================
/*

<div class="room-card">
    <h3>Room 1</h3>
    
    <div class="info-row">
        <span>Status:</span>
        <span id="room-status" class="status-vacant">VACANT</span>
    </div>
    
    <div class="info-row">
        <span>Occupancy:</span>
        <span id="occupancy-count">0</span>
    </div>
    
    <div class="info-row">
        <span>Last Update:</span>
        <span id="last-update">Never</span>
    </div>
</div>

<style>
.status-occupied {
    color: green;
    font-weight: bold;
}
.status-vacant {
    color: gray;
    font-weight: bold;
}
</style>

<script src="dashboard_auto_update.js"></script>

*/








