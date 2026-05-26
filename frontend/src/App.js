import { useState, useRef, useEffect } from "react";
import "./App.css";
import { Send, Film, Loader, Sparkles, User, TrendingUp } from "lucide-react";
import ReactMarkdown from "react-markdown";

const SUGGESTIONS = [
  { icon: Sparkles,   text: "Recommend something" },
  { icon: Film,       text: "Movies like Inception" },
  { icon: User,       text: "Who is Christopher Nolan?" },
  { icon: TrendingUp, text: "What's trending?" },
];

function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Hey! I'm Movie Meister 🎬 Ask me anything about movies — recommendations, actors, directors, vibes, you name it.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [preferences, setPreferences] = useState({});
  const bottomRef = useRef(null);

  // Derived: true once the user has sent their first message
  const hasChatted = messages.length > 1;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async (overrideText) => {
    const messageText = typeof overrideText === "string" ? overrideText : input;
    if (!messageText.trim() || loading) return;

    const userMessage = { role: "user", content: messageText.trim() };
    const updatedMessages = [...messages, userMessage];
    setMessages(updatedMessages);
    setInput("");
    setLoading(true);

    try {
      const history = updatedMessages.slice(1);

      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: userMessage.content,
          history: history,
          preferences: preferences,
        }),
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let firstToken = true;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop();

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const parsed = JSON.parse(line.slice(6));
            if (parsed.done) {
              if (parsed.preferences) setPreferences(parsed.preferences);
            } else if (parsed.token) {
              if (firstToken) {
                firstToken = false;
                setLoading(false);
                setMessages(prev => [...prev, { role: "assistant", content: parsed.token }]);
              } else {
                setMessages(prev => {
                  const updated = [...prev];
                  updated[updated.length - 1] = {
                    ...updated[updated.length - 1],
                    content: updated[updated.length - 1].content + parsed.token,
                  };
                  return updated;
                });
              }
            }
          } catch (e) {
            // ignore malformed chunks
          }
        }
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "Oops, something went wrong. Make sure the backend is running!",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className={`app${hasChatted ? " has-chatted" : ""}`}>

      {/* ── Empty / landing state ── */}
      <div className="empty-state">
        <div className="hero">
          <div className="hero-icon">
            <Film size={52} />
          </div>
          <h1 className="hero-title">Movie Meister</h1>
          <p className="hero-sub">Your personal movie expert</p>
        </div>

        <div className="empty-input-wrap">
          <div className="empty-input-row">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about movies..."
              rows={1}
              disabled={loading}
            />
            <button className="send-btn" onClick={sendMessage} disabled={loading || !input.trim()}>
              <Send size={18} />
            </button>
          </div>
          <div className="suggestions-dropdown">
            {SUGGESTIONS.map(({ icon: Icon, text }) => (
              <div key={text} className="suggestion-item" onClick={() => sendMessage(text)}>
                <Icon size={15} className="suggestion-icon" />
                <span>{text}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Chat state ── */}
      <div className="chat-state">
        <div className="chat-header">
          <Film size={18} />
          <span>Movie Meister</span>
        </div>

        <div className="messages">
          {messages.map((msg, i) => (
            <div key={i} className={`message ${msg.role}`}>
              {msg.role === "assistant" && <div className="avatar">M</div>}
              <div className="bubble">
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              </div>
            </div>
          ))}
          {loading && (
            <div className="message assistant">
              <div className="avatar">M</div>
              <div className="bubble typing">
                <Loader size={16} className="spin" />
                <span>Finding movies...</span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="input-area">
          <div className="input-inner">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about movies..."
              rows={1}
              disabled={loading}
            />
            <button className="send-btn" onClick={sendMessage} disabled={loading || !input.trim()}>
              <Send size={18} />
            </button>
          </div>
        </div>
      </div>

    </div>
  );
}

export default App;
