import { useState } from 'react'
import './App.css'

function App() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<string>("");
  const [imageUrl, setImageUrl] = useState<string>("");
  const [taskId, setTaskId] = useState<string>("");
  const [previewUrl, setPreviewUrl] = useState<string>("");

  const uploadFile = async () => {
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch(
      "http://127.0.0.1:8000/upload",
      {
        method: "POST",
        body: formData,
      }
    );

    console.log("⬅️ Response status:", res.status);

    const data = await res.json();
    console.log("📦 Response body:", data);

    setTaskId(data.task_id);
    setStatus("queued");

    // Backend watcher might not be started yet
    // First message gets missed
    setTimeout(() => {
      connectWebSocket(data.task_id);

    }, 300);
  };

  const connectWebSocket = (taskId: string) => {
    console.log("🔌 Connecting WS:", taskId);

    const ws = new WebSocket(`ws://127.0.0.1:8000/ws/${taskId}`);

    ws.onopen = () => {
      console.log("✅ WS connected");
    };

    ws.onmessage = (event) => {
      console.log("📡 WS message:", event.data);

      const newStatus = event.data;
      console.log("Status: ", newStatus);

      setStatus(newStatus);

      if (newStatus.startsWith("done")) {
        const path = newStatus.split(":")[1];
        const fullUrl = `http://127.0.0.1:8000/${path}`;
        console.log("🖼 Result URL:", fullUrl);
        setImageUrl(fullUrl);
        
        ws.close();
      }
      // if (newStatus.startsWith("done")) {
      //   const path = newStatus.split(":")[1];

      //   setImageUrl(`http://127.0.0.1:8000/${path}`);
      // }
    };

    ws.onclose = () => {
      console.log("WebSocket closed");
    };
    
    ws.onerror = (err) => {
      console.log("WebSocket error: ", err);
    };
  };

  return (
    <div style={{ padding: 40 }}>
      <h1>Distributed Image Processor</h1>

      <input type="file" onChange={(e) => {
        const selected = e.target.files?.[0];
        if (!selected) return;
        setFile(selected);

        setPreviewUrl(URL.createObjectURL(selected));

      }} />
      
      <br /><br />

      <button onClick={uploadFile}>
        Upload
      </button>

      <h3>Status: {status}</h3>

      {previewUrl && (
        <div>
          <h3>Original:</h3>
          <img src={previewUrl} width="300" />
        </div>
      )}

      {imageUrl && (
        <div>
          <h3>Result:</h3>
          <img src={imageUrl} width="300" />
        </div>
      )}
    </div>
  )
}

export default App
