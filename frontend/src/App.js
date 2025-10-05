import React, { useState, useCallback } from 'react';
import axios from 'axios';
import { LiveKitRoom } from '@livekit/components-react';
import '@livekit/components-styles'; // Use the base styles package
import JoinForm from './JoinForm';
import RoomDisplay from './RoomDisplay';
import './App.css';

// Assume your FastAPI server is running on localhost:8000
const FASTAPI_URL = process.env.REACT_APP_FASTAPI_URL || 'http://localhost:8000';

function App() {
  const [token, setToken] = useState(null);
  const [livekitUrl, setLivekitUrl] = useState('');
  const [error, setError] = useState(null);
  const [isConnecting, setIsConnecting] = useState(false);

  const handleJoin = useCallback(async (identity, roomName) => {
    setIsConnecting(true);
    setError(null);
    console.log(`Attempting to join room '${roomName}' as '${identity}' via ${FASTAPI_URL}`);

    try {
      const response = await axios.post(`${FASTAPI_URL}/get-token`, {
        identity,
        room_name: roomName,
      });

      if (response.data && response.data.token && response.data.livekit_url) {
        console.log('Token received:', response.data.token);
        console.log('LiveKit URL:', response.data.livekit_url);
        setToken(response.data.token);
        setLivekitUrl(response.data.livekit_url);
      } else {
        throw new Error('Invalid response from token server');
      }
    } catch (err) {
      console.error("Error fetching token:", err);
      setError(err.response?.data?.detail || err.message || 'Failed to get token');
      setToken(null); // Ensure token is null on error
      setLivekitUrl('');
    } finally {
      setIsConnecting(false);
    }
  }, []);

  const handleLeave = useCallback(() => {
    setToken(null);
    setLivekitUrl('');
    setError(null);
  }, []);

  return (
    <div className="App">
      <header className="App-header">
        <h1>LiveKit Agent Interview</h1>
      </header>
      <main>
        {error && <p style={{ color: 'red' }}>Error: {error}</p>}
        {isConnecting && <p>Connecting...</p>}

        {!token ? (
          <JoinForm onSubmit={handleJoin} />
        ) : (
          <LiveKitRoom
            serverUrl={livekitUrl}
            token={token}
            connect={true}
            audio={true} // Request microphone access
            video={false} // No video needed for this example
            onDisconnected={handleLeave} // Reset state when disconnected
            onError={(err) => {
              console.error('LiveKit Connection Error:', err);
              setError(`LiveKit Connection Failed: ${err.message}`);
              handleLeave(); // Reset state on connection error
            }}
          >
            {/* RoomDisplay will be rendered inside the LiveKitRoom context */}
            <RoomDisplay onLeave={handleLeave} />
          </LiveKitRoom>
        )}
      </main>
    </div>
  );
}

export default App;
