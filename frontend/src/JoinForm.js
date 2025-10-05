import React, { useState } from 'react';

function JoinForm({ onSubmit }) {
  const [identity, setIdentity] = useState('');
  const [roomName, setRoomName] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (identity && roomName) {
      onSubmit(identity, roomName);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      <h2>Join LiveKit Room</h2>
      <div>
        <label htmlFor="identity">Identity:</label>
        <input
          type="text"
          id="identity"
          value={identity}
          onChange={(e) => setIdentity(e.target.value)}
          required
        />
      </div>
      <div>
        <label htmlFor="roomName">Room Name:</label>
        <input
          type="text"
          id="roomName"
          value={roomName}
          onChange={(e) => setRoomName(e.target.value)}
          required
        />
      </div>
      <button type="submit">Join Room</button>
    </form>
  );
}

export default JoinForm; 