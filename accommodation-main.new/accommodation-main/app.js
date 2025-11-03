const { createApp, ref, onMounted, watch } = Vue;

const API_BASE_URL = 'http://localhost:5000';

createApp({
    setup() {
        // ---- STATE MANAGEMENT ----
        const activePage = ref('dashboard');
        const showEmergencyModal = ref(false);
        const isLoginView = ref(true); 

        // State for user authentication and login
        const token = ref(null);
        const username = ref('');
        const password = ref('');
        const isAuthenticated = ref(false);
        const loginError = ref('');
        const isLoggingIn = ref(false);
        const isAdmin = ref(false);

        // State for adding a user
        const newUserData = ref({ user_name: '', password: '' });
        const isAddingUser = ref(false);
        const addUserMessage = ref('');

        // Data fetched from the API
        const stats = ref({
            totalRooms: 0,
            occupied: 0,
            visitors: 0
        });
        const rooms = ref([]);
        const dailyReports = ref([]);
        const blockedRfidCards = ref([]);
        const users = ref([]);

        // Local state for UI components (initialized empty - populated from database)
        const accessLogs = ref([]);
        const visitors = ref([]);
        const newVisitor = ref({ name: '', purpose: '', cardUid: '', expiry: '', room: '' });
        const rfidCardToBlock = ref('');
        const schoolIdToBlock = ref('');
        const blockedUsers = ref([]);
        const selectedRoom = ref('');
        
        // ---- USER & CARD MANAGEMENT STATE ----
        const cardUsers = ref([]);
        const newCardUser = ref({
            firstName: '',
            lastName: '',
            program: '',
            schoolId: '',
            cardUid: ''
        });

        // ---- VISITOR ALERTS & ACTIVITY REPORTS ----
        const overdueVisitors = ref([]);
        const minuteActivityReport = ref([]);
        const showVisitorAlerts = ref(false);

        // ---- CAMERA STREAMING STATE ----
        const availableCameras = ref([]);
        const selectedCameraId = ref('');
        const stream = ref(null);
        const cameraError = ref('');
        const cameraVideo = ref(null); // Vue ref to bind to the <video> element
        // New state for room management
        const newRoomNumber = ref(null);
        
// ---- ROOM MODAL STATE ----
const showRoomModal = ref(false);
const selectedRoomDetails = ref(null);
const roomOccupant = ref(null);
const roomAccessLogs = ref([]);

// ---- DOOR CONTROL STATE ----
const selectedRooms = ref([]);
const isSelectingRooms = ref(false);

// ---- NOTIFICATION STATE ----
const notification = ref({
    show: false,
    message: '',
    type: 'info' // 'success', 'error', 'warning', 'info'
});
        
        // ---- ANALYTICS STATE ----
        const analyticsData = ref({
            occupancyTrend: [],
            accessTrends: [],
            visitorStats: {},
            roomUtilization: [],
            accessMethods: {},
            dailyActivity: []
        });
        const chartInstances = ref({});

        // ---- API COMMUNICATION HELPER FUNCTION ----
        const callApi = async (url, options = {}) => {
            if (!token.value) {
                console.error("API call failed: No authentication token found.");
                return;
            }

            const headers = {
                ...options.headers,
                'Authorization': `Bearer ${token.value}`,
                'Content-Type': 'application/json'
            };

            const response = await fetch(`${API_BASE_URL}${url}`, {
                ...options,
                headers
            });

            if (!response.ok) {
                // Handle 401 Unauthorized - token expired or invalid
                if (response.status === 401) {
                    showNotification('Session expired. Please log in again.', 'warning');
                    // Auto-logout after a short delay
                    setTimeout(() => {
                        logout();
                    }, 2000);
                }
                
                const errorData = await response.json().catch(() => ({ message: 'Unknown error' }));
                throw new Error(errorData.message || `API call failed with status ${response.status}`);
            }

            return response.json();
        };

        // ---- AUTHENTICATION ----
        const login = async () => {
            isLoggingIn.value = true;
            loginError.value = '';
            try {
                const response = await fetch(`${API_BASE_URL}/api/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        user_name: username.value,
                        password: password.value
                    })
                });

                if (response.ok) {
                    const data = await response.json();
                    localStorage.setItem('acom_token',data.token)
                    token.value = data.token;
                    isAuthenticated.value = true;
                    // Simulating a backend that returns the user's role.
                    // For this example, we'll hardcode 'admin' for a specific user.
                    if (username.value === 'admin') {
                        isAdmin.value = true;
                    } else {
                        isAdmin.value = false;
                    }
                    
                    activePage.value = 'dashboard';
                    await fetchAllData();
                    startAutoRefresh(); // Start real-time monitoring
                } else {
                    const errorData = await response.json();
                    loginError.value = errorData.message || "Invalid credentials.";
                }
            } catch (error) {
                console.error("Network or server error:", error);
                loginError.value = "An error occurred. Please try again.";
            } finally {
                isLoggingIn.value = false;
            }
        };

        const logout = () => {
            stopAutoRefresh(); // Stop real-time monitoring
            token.value = null;
            localStorage.clear();
            isAuthenticated.value = false;
            isAdmin.value = false;
            activePage.value = 'dashboard';
            isLoginView.value = true; 
        };
        
        const toggleView = () => {
          isLoginView.value = !isLoginView.value;
          loginError.value = '';
          addUserMessage.value = '';
          username.value = '';
          password.value = '';
          newUserData.value = { user_name: '', password: '' };
        };

        // ---- ADD USER FUNCTIONALITY ----
        const addUser = async () => {
            isAddingUser.value = true;
            addUserMessage.value = '';
            try {
                const response = await fetch(`${API_BASE_URL}/api/signup`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(newUserData.value)
                });
                
                if (response.ok) {
                    addUserMessage.value = `User '${newUserData.value.user_name}' added successfully! You can now log in.`;
                    newUserData.value = { user_name: '', password: '' };
                    setTimeout(() => {
                       isLoginView.value = true;
                       addUserMessage.value = '';
                    }, 3000); 
                } else {
                    const errorData = await response.json();
                    addUserMessage.value = `Failed to add user: ${errorData.message || 'Unknown error'}`;
                }
            } catch (error) {
                console.error("Failed to add user:", error);
                addUserMessage.value = "An error occurred. Please try again.";
            } finally {
                isAddingUser.value = false;
            }
        };
        
        // ---- USER MANAGEMENT FUNCTIONS ----
        const fetchUsers = async () => {
            try {
                const response = await callApi('/api/users');
                users.value = response.users;
            } catch (error) {
                console.error("Failed to fetch users:", error);
            }
        };

        const deleteUser = async (userId) => {
            try {
                const response = await callApi(`/api/delete_user/${userId}`, { method: 'DELETE' });
                // Re-fetch the user list to update the UI
                await fetchUsers();
            } catch (error) {
                console.error("Failed to delete user:", error);
            }
        };

        // ---- DATA FETCHING ----
        const fetchCardUsers = async () => {
            try {
                const data = await callApi('/api/card_users'); // Endpoint to get all assigned cards
                cardUsers.value = data.users || [];
            } catch (error) {
                console.error("Failed to fetch card users:", error);
            }
        };

        const fetchDashboardStats = async () => {
            try {
                const data = await callApi('/api/dashboard_stats');
                stats.value = data;
                accessLogs.value = data.accessLogs;
            } catch (error) {
                console.error("Failed to fetch dashboard stats:", error);
            }
        };

        const fetchRooms = async () => {
            try {
                const data = await callApi('/api/rooms');
                rooms.value = data;
            } catch (error) {
                console.error("Failed to fetch rooms:", error);
            }
        };

        const fetchDailyReports = async () => {
            try {
                const data = await callApi('/api/daily_reports');
                dailyReports.value = data;
            } catch (error) {
                console.error("Failed to fetch daily reports:", error);
            }
        };

        const fetchBlockedRfidCards = async () => {
            try {
                const data = await callApi('/api/blocked_rfids');
                blockedRfidCards.value = data;
            } catch (error) {
                console.error("Failed to fetch blocked RFID cards:", error);
            }
        };

        const fetchVisitors = async () => {
            try {
                const data = await callApi('/api/visitors');
                visitors.value = data.visitors || [];
            } catch (error) {
                console.error("Failed to fetch visitors:", error);
            }
        };

        const fetchOverdueVisitors = async () => {
            try {
                const data = await callApi('/api/visitors/overdue_checkouts');
                overdueVisitors.value = data.alerts || [];
                
                // Show notification if there are overdue visitors
                if (data.overdue_count > 0) {
                    showNotification(`⚠️ ${data.overdue_count} visitor(s) did not check out on time!`, 'warning');
                }
            } catch (error) {
                console.error("Failed to fetch overdue visitors:", error);
            }
        };

        const fetchMinuteActivityReport = async (minutes = 60) => {
            try {
                const data = await callApi(`/api/reports/minute_activity?minutes=${minutes}`);
                minuteActivityReport.value = data.activities || [];
            } catch (error) {
                console.error("Failed to fetch activity report:", error);
            }
        };

        const fetchAllData = async () => {
            await Promise.all([
                fetchDashboardStats(),
                fetchRooms(),
                fetchDailyReports(),
                fetchBlockedRfidCards(),
                fetchBlockedUsers(),
                fetchCardUsers(),
                fetchVisitors(),
                fetchAnalyticsData(),
                fetchOverdueVisitors(),
                fetchMinuteActivityReport(60),
            ]);
        };

        // ---- ANALYTICS DATA FETCHING ----
        const fetchAnalyticsData = async () => {
            try {
                const data = await callApi('/api/analytics');
                analyticsData.value = data;
            } catch (error) {
                console.error("Failed to fetch analytics data:", error);
            }
        };

        // ---- CAMERA FUNCTIONS ----

        /**
         * Stops the current camera stream by stopping all tracks.
         */
        const stopCamera = () => {
            if (stream.value) {
                stream.value.getTracks().forEach(track => track.stop());
                stream.value = null;
                if (cameraVideo.value) {
                    cameraVideo.value.srcObject = null;
                }
            }
        };

        /**
         * Enumerates all available video input devices (cameras).
         */
        const getAvailableCameras = async () => {
            cameraError.value = '';
            availableCameras.value = [];
            // We use getUserMedia briefly to trigger permission request, which is required
            // to get non-empty device labels in many browsers (e.g., Chrome).
            let tempStream = null;
            try {
                // Request minimal stream (just video)
                tempStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });

                const devices = await navigator.mediaDevices.enumerateDevices();
                const videoDevices = devices.filter(device => device.kind === 'videoinput');
                
                if (videoDevices.length > 0) {
                    availableCameras.value = videoDevices;
                    // Select the first device by default if none is selected
                    if (!selectedCameraId.value) {
                        selectedCameraId.value = videoDevices[0].deviceId;
                    }
                } else {
                    cameraError.value = 'No video input devices found. Check connections.';
                }
            } catch (e) {
                console.error("Error enumerating devices or getting stream:", e);
                if (e.name === "NotAllowedError" || e.name === "SecurityError") {
                    cameraError.value = 'Permission required. Click "Start Feed" to prompt for camera access.';
                } else {
                    cameraError.value = 'Cannot access media devices.';
                }
            } finally {
                // Stop the temporary stream immediately
                if (tempStream) {
                    tempStream.getTracks().forEach(track => track.stop());
                }
            }
        };

        /**
         * Starts the camera stream using the currently selected device ID.
         */
        const startCamera = async () => {
            if (!selectedCameraId.value) {
                cameraError.value = 'Please select a camera device first.';
                return;
            }

            stopCamera(); // Stop any running stream
            cameraError.value = '';

            const constraints = {
                video: {
                    deviceId: { exact: selectedCameraId.value }
                },
                audio: false
            };

            try {
                const newStream = await navigator.mediaDevices.getUserMedia(constraints);
                stream.value = newStream;
                
                // Connect the stream to the video element
                if (cameraVideo.value) {
                    cameraVideo.value.srcObject = newStream;
                    await cameraVideo.value.play();
                }

            } catch (err) {
                console.error("Error accessing camera:", err);
                stream.value = null;
                if (err.name === "NotAllowedError" || err.name === "SecurityError") {
                    cameraError.value = 'Permission denied. Please allow camera access in your browser settings.';
                } else if (err.name === "NotFoundError") {
                     cameraError.value = 'Selected camera not found or already in use.';
                } else {
                    cameraError.value = `Failed to start camera: ${err.message}`;
                }
            }
        };

         /**
             * Adds a new room to the system via API.
             */
         const addRoom = async () => {
            if (!newRoomNumber.value || newRoomNumber.value <= 0) {
                console.error("Invalid room number provided.");
                return;
            }
            
            // Prevent adding if room already exists in local list (optional client-side check)
            if (rooms.value.some(r => r.number === newRoomNumber.value)) {
                console.error(`Room ${newRoomNumber.value} already exists.`);
                return;
            }

            try {
                const payload = {
                    room_number: newRoomNumber.value,
                };

                // POST request to the rooms API endpoint
                await callApi('/api/rooms', {
                    method: 'POST',
                    body: JSON.stringify(payload)
                });

                // If successful, clear the input and refresh the room list and stats
                newRoomNumber.value = null;
                await fetchRooms();
                await fetchDashboardStats();

            } catch (error) {
                console.error("Failed to add room via API:", error);
            }
        };

        /**
         * Removes a room from the system via API.
         */
        const removeRoom = async (roomNumber) => {
            if (!roomNumber) return;

            // Simple check before deleting
            if (!confirm(`Are you sure you want to permanently remove Room ${roomNumber}?`)) {
                return;
            }

            try {
                // DELETE request to the specific room API endpoint
                await callApi(`/api/rooms/${roomNumber}`, {
                    method: 'DELETE',
                    body: JSON.stringify(roomNumber)
                });

                // If successful, refresh the room list and stats
                await fetchRooms();
                await fetchDashboardStats();

            } catch (error) {
                console.error(`Failed to remove room ${roomNumber} via API:`, error);
            }
        };

        // ---- ROOM MODAL METHODS ----
        /**
         * Shows room details modal with occupant and access information
         */
        const showRoomDetails = async (room) => {
            selectedRoomDetails.value = room;
            showRoomModal.value = true;
            
            // Fetch room occupant details
            await fetchRoomOccupant(room.id);
            
            // Fetch recent access logs for this room
            await fetchRoomAccessLogs(room.id);
        };

        /**
         * Fetches the current occupant of a room
         */
        const fetchRoomOccupant = async (roomId) => {
            try {
                const data = await callApi(`/api/room/${roomId}/occupant`);
                roomOccupant.value = data.occupant;
            } catch (error) {
                console.error("Failed to fetch room occupant:", error);
                roomOccupant.value = null;
            }
        };

        /**
         * Fetches recent access logs for a specific room
         */
        const fetchRoomAccessLogs = async (roomId) => {
            try {
                const data = await callApi(`/api/room/${roomId}/access_logs`);
                roomAccessLogs.value = data.accessLogs || [];
            } catch (error) {
                console.error("Failed to fetch room access logs:", error);
                roomAccessLogs.value = [];
            }
        };

        /**
         * Closes the room details modal
         */
const closeRoomModal = () => {
    showRoomModal.value = false;
    selectedRoomDetails.value = null;
    roomOccupant.value = null;
    roomAccessLogs.value = [];
};

// ---- NOTIFICATION FUNCTION ----
const showNotification = (message, type = 'info') => {
    notification.value = {
        show: true,
        message,
        type
    };
    
    // Auto-hide after 4 seconds
    setTimeout(() => {
        notification.value.show = false;
    }, 4000);
};

// ---- DOOR CONTROL FUNCTIONS ----
const lockAllDoors = async () => {
    try {
        const data = await callApi('/api/doors/lock_all', {
            method: 'POST'
        });
        showNotification('All doors locked successfully', 'success');
        await fetchAllData(); // Refresh data
    } catch (error) {
        showNotification('Error locking all doors: ' + error.message, 'error');
    }
};

const unlockAllDoors = async () => {
    try {
        const data = await callApi('/api/doors/unlock_all', {
            method: 'POST'
        });
        showNotification('All doors unlocked successfully', 'success');
        await fetchAllData(); // Refresh data
    } catch (error) {
        showNotification('Error unlocking all doors: ' + error.message, 'error');
    }
};

const toggleRoomSelection = (roomId) => {
    const index = selectedRooms.value.indexOf(roomId);
    if (index > -1) {
        selectedRooms.value.splice(index, 1);
    } else {
        selectedRooms.value.push(roomId);
    }
};

const selectAllRooms = () => {
    selectedRooms.value = rooms.value.map(room => room.id);
};

const clearRoomSelection = () => {
    selectedRooms.value = [];
};

const bulkLockSelected = async () => {
    if (selectedRooms.value.length === 0) {
        showNotification('Please select rooms to lock', 'warning');
        return;
    }
    
    try {
        const data = await callApi('/api/doors/bulk_operation', {
            method: 'POST',
            body: JSON.stringify({
                room_ids: selectedRooms.value,
                operation: 'lock'
            })
        });
        
        showNotification(`Locked ${selectedRooms.value.length} rooms successfully`, 'success');
        selectedRooms.value = [];
        isSelectingRooms.value = false;
        await fetchAllData();
    } catch (error) {
        showNotification('Error locking selected rooms: ' + error.message, 'error');
    }
};

const bulkUnlockSelected = async () => {
    if (selectedRooms.value.length === 0) {
        showNotification('Please select rooms to unlock', 'warning');
        return;
    }
    
    try {
        const data = await callApi('/api/doors/bulk_operation', {
            method: 'POST',
            body: JSON.stringify({
                room_ids: selectedRooms.value,
                operation: 'unlock'
            })
        });
        
        showNotification(`Unlocked ${selectedRooms.value.length} rooms successfully`, 'success');
        selectedRooms.value = [];
        isSelectingRooms.value = false;
        await fetchAllData();
    } catch (error) {
        showNotification('Error unlocking selected rooms: ' + error.message, 'error');
    }
};

const toggleDoorStatus = async (roomId) => {
    try {
        const data = await callApi(`/api/doors/toggle/${roomId}`, {
            method: 'POST'
        });
        showNotification(data.message, 'success');
        await fetchAllData(); // Refresh data
    } catch (error) {
        showNotification('Error toggling door status: ' + error.message, 'error');
    }
};

        // ---- CHART CREATION FUNCTIONS ----
        const createOccupancyChart = (canvasId) => {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            // Destroy existing chart if it exists
            if (chartInstances.value[canvasId]) {
                chartInstances.value[canvasId].destroy();
            }

            const data = analyticsData.value.occupancyTrend || [];
            chartInstances.value[canvasId] = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.map(item => item.date),
                    datasets: [{
                        label: 'Occupied Rooms',
                        data: data.map(item => item.occupied),
                        borderColor: '#3b82f6',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                        tension: 0.4,
                        fill: true
                    }, {
                        label: 'Total Rooms',
                        data: data.map(item => item.total),
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            labels: { color: '#e5e7eb' }
                        }
                    },
                    scales: {
                        x: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' } },
                        y: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' } }
                    }
                }
            });
        };

        const createAccessMethodsChart = (canvasId) => {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            if (chartInstances.value[canvasId]) {
                chartInstances.value[canvasId].destroy();
            }

            const data = analyticsData.value.accessMethods || {};
            chartInstances.value[canvasId] = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: Object.keys(data),
                    datasets: [{
                        data: Object.values(data),
                        backgroundColor: ['#3b82f6', '#10b981', '#f59e0b', '#ef4444'],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: { color: '#e5e7eb', padding: 20 }
                        }
                    }
                }
            });
        };

        const createRoomUtilizationChart = (canvasId) => {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            if (chartInstances.value[canvasId]) {
                chartInstances.value[canvasId].destroy();
            }

            const data = analyticsData.value.roomUtilization || [];
            chartInstances.value[canvasId] = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.map(item => `Room ${item.roomNumber}`),
                    datasets: [{
                        label: 'Utilization %',
                        data: data.map(item => item.utilization),
                        backgroundColor: '#3b82f6',
                        borderColor: '#1d4ed8',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            labels: { color: '#e5e7eb' }
                        }
                    },
                    scales: {
                        x: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' } },
                        y: { 
                            ticks: { color: '#9ca3af' }, 
                            grid: { color: '#374151' },
                            beginAtZero: true,
                            max: 100
                        }
                    }
                }
            });
        };

        const createDailyActivityChart = (canvasId) => {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return;

            if (chartInstances.value[canvasId]) {
                chartInstances.value[canvasId].destroy();
            }

            const data = analyticsData.value.dailyActivity || [];
            chartInstances.value[canvasId] = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.map(item => item.hour + ':00'),
                    datasets: [{
                        label: 'Access Attempts',
                        data: data.map(item => item.attempts),
                        backgroundColor: 'rgba(59, 130, 246, 0.8)',
                        borderColor: '#3b82f6',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            labels: { color: '#e5e7eb' }
                        }
                    },
                    scales: {
                        x: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' } },
                        y: { ticks: { color: '#9ca3af' }, grid: { color: '#374151' } }
                    }
                }
            });
        };

        const initializeCharts = () => {
            // Wait for DOM to be ready
            setTimeout(() => {
                createOccupancyChart('occupancyChart');
                createAccessMethodsChart('accessMethodsChart');
                createRoomUtilizationChart('roomUtilizationChart');
                createDailyActivityChart('dailyActivityChart');
            }, 100);
        };

        // ---- ACTION METHODS ----
        const assignCardToUser = async () => {
            try {
                const response = await callApi('/api/add/user', {
                    method: 'POST',
                    body: JSON.stringify(newCardUser.value)
                });
                
                // Show success message with allocated room
                if (response && response.roomNumber) {
                    showNotification(
                        `User registered successfully! Allocated to Room ${response.roomNumber}`, 
                        'success'
                    );
                } else {
                    showNotification('User registered successfully!', 'success');
                }
                
                await fetchCardUsers();
                await fetchAllData(); // Refresh room data to show new occupancy
                
                // Reset the form
                newCardUser.value = {
                    firstName: '',
                    lastName: '',
                    program: '',
                    schoolId: '',
                    cardUid: ''
                };
            } catch (error) {
                console.error("Failed to assign card to user:", error);
                showNotification(error.message || "Could not assign card to user", 'error');
            }
        };

        const removeCardUser = async (userId) => {
             try {
                const response = await callApi(`/api/remove/user/${userId}`, {
                    method: 'DELETE'
                });
                
                // Show success message with freed room info
                if (response && response.freedRoom) {
                    showNotification(
                        `User removed successfully. Room ${response.freedRoom} is now available.`, 
                        'success'
                    );
                } else {
                    showNotification('User removed successfully', 'success');
                }
                
                await fetchCardUsers();
                await fetchAllData(); // Refresh room data to show updated occupancy
            } catch (error) {
                console.error("Failed to remove card user:", error);
                showNotification(error.message || "Could not remove user", 'error');
            }
        };

        // ---- ACTION METHODS ----
        const addVisitor = async () => {
            try {
                const response = await callApi('/api/add/visitor', {
                    method: 'POST',
                    body: JSON.stringify(newVisitor.value)
                });
                
                // Show success notification with visitor details
                if (response && response.visitor) {
                    showNotification(
                        `Visitor "${response.visitor.name}" registered for Room ${response.visitor.room}`, 
                        'success'
                    );
                } else {
                    showNotification('Visitor registered successfully!', 'success');
                }
                
                // Refresh data
                await fetchVisitors();
                await fetchRooms(); // Room status may have changed
                
                // Reset form
                newVisitor.value = { name: '', purpose: '', cardUid: '', room: '', expiry: '' };
            } catch (error) {
                console.error("Failed to add visitor:", error);
                showNotification(error.message || "Could not register visitor", 'error');
            }
        };

        const removeVisitor = async (visitorId) => {
            try {
                const response = await callApi(`/api/remove/visitor/${visitorId}`, {
                    method: 'DELETE'
                });
                
                showNotification('Visitor removed successfully', 'success');
                
                // Refresh data
                await fetchVisitors();
                await fetchRooms(); // Room may have been freed
            } catch (error) {
                console.error("Failed to remove visitor:", error);
                showNotification(error.message || "Could not remove visitor", 'error');
            }
        };
        
        const resolveOverdueVisitor = async (visitorId) => {
            if (!confirm('Mark this overdue visitor issue as resolved? This will remove them from the alerts list.')) {
                return;
            }
            
            try {
                // Simply remove the visitor (they're overdue anyway)
                await removeVisitor(visitorId);
                await fetchOverdueVisitors(); // Refresh overdue list
                showNotification('Overdue visitor issue resolved', 'success');
            } catch (error) {
                console.error("Failed to resolve overdue visitor:", error);
                showNotification('Could not resolve issue', 'error');
            }
        };

        const lockDoor = async (roomNumber) => {
            try {
                await callApi(`/api/lock_door/${roomNumber}`, { method: 'POST' });
                await fetchRooms();
            } catch (error) {
                console.error("Failed to lock door:", error);
            }
        };

        const unlockDoor = async (roomNumber) => {
            try {
                await callApi(`/api/unlock_door/${roomNumber}`, { method: 'POST' });
                await fetchRooms();
            } catch (error) {
                console.error("Failed to unlock door:", error);
            }
        };

        const toggleRoomLock = async (roomId) => {
            const room = rooms.value.find(r => r.id === roomId);
            if (!room) return;
            
            if (room.locked) {
                await unlockDoor(roomId);
            } else {
                await lockDoor(roomId);
            }
        };

        const emergencyUnlockAll = () => {
            showEmergencyModal.value = true;
        };

        const confirmEmergencyUnlock = async () => {
            try {
                await callApi('/api/emergency_unlock_all', { 
                    method: 'POST', 
                    body: JSON.stringify({status: true}) 
                });
                await fetchRooms();
                showEmergencyModal.value = false;
            } catch (error) {
                console.error("Emergency unlock failed:", error);
            }
        };

        const cancelEmergencyUnlock = () => {
            showEmergencyModal.value = false;
        };

        const blockRfidCard = async () => {
            if (rfidCardToBlock.value) {
                try {
                    await callApi('/api/block_rfid', {
                        method: 'POST',
                        body: JSON.stringify({ rfid_card: rfidCardToBlock.value })
                    });
                    await fetchBlockedRfidCards();
                    rfidCardToBlock.value = '';
                } catch (error) {
                    console.error("Failed to block RFID card:", error);
                }
            }
        };
        
        // ---- BLOCK USER BY SCHOOL ID ----
        const fetchBlockedUsers = async () => {
            try {
                const data = await callApi('/api/blocked_users');
                blockedUsers.value = data.blockedUsers || [];
            } catch (error) {
                console.error("Failed to fetch blocked users:", error);
            }
        };
        
        const blockUserBySchoolId = async () => {
            if (!schoolIdToBlock.value) {
                showNotification("Please enter a School ID", 'error');
                return;
            }
            
            if (!confirm(`Are you sure you want to block user with School ID: ${schoolIdToBlock.value}?\n\nThis will:\n- Deactivate their card\n- Free up their room\n- Deny all future access`)) {
                return;
            }
            
            try {
                const response = await callApi('/api/block_user_by_school_id', {
                    method: 'POST',
                    body: JSON.stringify({ school_id: schoolIdToBlock.value })
                });
                
                if (response.success) {
                    const roomMsg = response.user.roomFreed ? ` Room ${response.user.roomFreed} freed.` : '';
                    showNotification(`User ${response.user.name} has been blocked.${roomMsg}`, 'success');
                    await fetchBlockedUsers();
                    await fetchCardUsers();
                    await fetchRooms();  // Refresh rooms to show freed room
                    schoolIdToBlock.value = '';
                } else {
                    showNotification(response.message || 'Failed to block user', 'error');
                }
            } catch (error) {
                console.error("Failed to block user by school ID:", error);
                showNotification(error.message || "Could not block user", 'error');
            }
        };
        
        const activateUserBySchoolId = async () => {
            if (!schoolIdToBlock.value) {
                showNotification("Please enter a School ID", 'error');
                return;
            }
            
            if (!confirm(`Are you sure you want to activate user with School ID: ${schoolIdToBlock.value}?\n\nThis will:\n- Reactivate their card\n- Allow them to access the system again`)) {
                return;
            }
            
            try {
                const response = await callApi('/api/activate_user_by_school_id', {
                    method: 'POST',
                    body: JSON.stringify({ school_id: schoolIdToBlock.value })
                });
                
                if (response.success) {
                    showNotification(`User ${response.user.name} has been activated and can now access`, 'success');
                    await fetchBlockedUsers();
                    await fetchCardUsers();
                    schoolIdToBlock.value = '';
                } else {
                    showNotification(response.message || 'Failed to activate user', 'error');
                }
            } catch (error) {
                console.error("Failed to activate user by school ID:", error);
                showNotification(error.message || "Could not activate user", 'error');
            }
        };
        
        // ---- COMPUTED PROPERTIES ----
        const isLocked = (roomNumber) => {
            const room = rooms.value.find(r => r.number === roomNumber);
            return room ? room.locked : false;
        };
        
        // ---- REAL-TIME MONITORING ----
        let autoRefreshInterval = null;
        
        const startAutoRefresh = () => {
            // Refresh dashboard data every 3 seconds for real-time monitoring
            if (autoRefreshInterval) {
                clearInterval(autoRefreshInterval);
            }
            
            autoRefreshInterval = setInterval(async () => {
                if (isAuthenticated.value) {
                    // Refresh critical real-time data regardless of page
                    try {
                        await Promise.all([
                            fetchDashboardStats(), // Updates access logs and stats
                            fetchRooms(),          // Updates room status with In/Out
                            fetchVisitors(),       // Updates visitor list
                            fetchOverdueVisitors(),// Check for overdue checkouts
                            fetchMinuteActivityReport(60) // Update minute reports
                        ]);
                    } catch (error) {
                        console.error('Auto-refresh error:', error);
                    }
                }
            }, 3000); // Refresh every 3 seconds
        };
        
        const stopAutoRefresh = () => {
            if (autoRefreshInterval) {
                clearInterval(autoRefreshInterval);
                autoRefreshInterval = null;
            }
        };
        
        // ---- LIFECYCLE HOOKS ----
        onMounted(() => {
            const storedToken = localStorage.getItem('acom_token');
            if (storedToken) {
                token.value = storedToken;
                isAuthenticated.value = true;
                fetchAllData();
                startAutoRefresh(); // Start real-time monitoring
            } else {
                isLoginView.value = true; // Show login view if not authenticated
            }
            // Try to populate the camera list immediately
            getAvailableCameras(); 
        });

        // Watch for activePage changes to control the stream
        watch(activePage, (newPage, oldPage) => {
            if (oldPage === 'camera' && newPage !== 'camera') {
                stopCamera();
            }
            
            if (newPage === 'security' && isAdmin.value) {
                fetchUsers();
            }
            
            if (newPage === 'camera' && !availableCameras.value.length) {
                getAvailableCameras();
            }
            if (newPage === 'userManagement') {
                fetchCardUsers();
            }
            
            // Initialize charts when dashboard is accessed
            if (newPage === 'dashboard') {
                setTimeout(() => {
                    initializeCharts();
                }, 200);
            }
        });

        // Watch for analytics data changes
        watch(analyticsData, () => {
            if (activePage.value === 'dashboard') {
                setTimeout(() => {
                    initializeCharts();
                }, 100);
            }
        }, { deep: true });


        return {
            activePage,
            showEmergencyModal,
            isLoginView,
            token,
            username,
            password,
            isAuthenticated,
            loginError,
            isLoggingIn,
            isAdmin,
            newUserData,
            isAddingUser,
            addUserMessage,
            stats,
            accessLogs,
            rooms,
            visitors,
            newVisitor,
            dailyReports,
            rfidCardToBlock,
            blockedRfidCards,
            schoolIdToBlock,
            blockedUsers,
            selectedRoom,
            users,
            cardUsers,
            newCardUser,
            // Camera State and Methods
            availableCameras,
            selectedCameraId,
            stream,
            cameraError,
            cameraVideo, // Expose the video element ref
            getAvailableCameras,
            startCamera,
            // Existing Methods
            login,
            logout,
            toggleView,
            addUser,
            addVisitor,
            removeVisitor,
            resolveOverdueVisitor,
            fetchVisitors,
            lockDoor,
            unlockDoor,
            toggleRoomLock,
            isLocked,
            emergencyUnlockAll,
            confirmEmergencyUnlock,
            cancelEmergencyUnlock,
            blockRfidCard,
            blockUserBySchoolId,
            activateUserBySchoolId,
            fetchBlockedUsers,
            fetchUsers,
            deleteUser,
            assignCardToUser,
            removeCardUser,
            newRoomNumber, 
            addRoom,
            removeRoom,
            // Notification System
            notification,
            showNotification,
            // Door Control Functions
            lockAllDoors,
            unlockAllDoors,
            toggleDoorStatus,
            // Bulk Room Selection
            selectedRooms,
            isSelectingRooms,
            toggleRoomSelection,
            selectAllRooms,
            clearRoomSelection,
            bulkLockSelected,
            bulkUnlockSelected,
            // Room Modal State and Methods
            showRoomModal,
            selectedRoomDetails,
            roomOccupant,
            roomAccessLogs,
            showRoomDetails,
            closeRoomModal,
            // Analytics State and Functions
            analyticsData,
            chartInstances,
            fetchAnalyticsData,
            initializeCharts,
            // Visitor Alerts & Activity Reports
            overdueVisitors,
            minuteActivityReport,
            showVisitorAlerts,
            fetchOverdueVisitors,
            fetchMinuteActivityReport,
        };
    }
}).mount('#app');