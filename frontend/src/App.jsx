import { useState, useEffect } from 'react';
import axios from 'axios';
import bgGif from "./assets/bg1.gif";
import keyGif from "./assets/Key.gif";
import tempoGif from "./assets/Tempo.gif";
import moodGif from "./assets/Mood.gif";
import notesGif from "./assets/Notes.gif";
import chordsGif from "./assets/Chords.gif";
import ragaGif from "./assets/Raga.gif";

const App = () => {
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState('');
  const [analysis, setAnalysis] = useState(null);
  const [audioUrl, setAudioUrl] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');

  // Load history from localStorage on mount
  useEffect(() => {
    const saved = localStorage.getItem('music_history_v2');
    if (saved) setHistory(JSON.parse(saved));
  }, []);

  const handleFile = (e) => setFile(e.target.files[0]);

  const analyze = async (type) => {
    if (type === 'file' && !file) return alert('Please choose a file');
    if (type === 'stream' && !url) return alert('Please paste a YouTube URL');

    setLoading(true);
    try {
      let res;
      if (type === 'file') {
        const formData = new FormData();
        formData.append('file', file);
        res = await axios.post('http://localhost:5000/upload', formData);
      } else {
        res = await axios.post('http://localhost:5000/analyze_youtube', { url });
      }

      const data = res.data;
      // Backend returns { analysis: {...}, file_url: "..." }
      if (data.analysis) {
        setAnalysis(data.analysis);
        setAudioUrl(data.file_url);

        // Update history
        const historyItem = {
          filename: type === 'file' ? file.name : 'YouTube Stream',
          ...data.analysis,
          audioUrl: data.file_url
        };
        const updatedHistory = [historyItem, ...history.filter(h => h.filename !== historyItem.filename)].slice(0, 15);
        setHistory(updatedHistory);
        localStorage.setItem('music_history_v2', JSON.stringify(updatedHistory));
      }
    } catch (err) {
      console.error(err);
      alert('Analysis failed. Make sure backend is running on port 5000.');
    } finally {
      setLoading(false);
    }
  };

  const downloadFile = () => {
    if (!audioUrl) return;
    const link = document.createElement('a');
    link.href = audioUrl;
    link.setAttribute('download', analysis?.filename || 'song.mp3');
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const filteredHistory = history.filter(item =>
    item.filename.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="app-shell"
      style={{
        backgroundImage: `url(${bgGif})`,
        backgroundSize: "cover",
        backgroundPosition: "center",
        minHeight: "100vh",
      }}>

      {/* Top Header */}
      <header className="top-nav">
        <p className="slogan">Play. Analyze. Understand Your Music.</p>
      </header>

      <main className="dashboard-main">
        <div className="dashboard-container">
          {/* Left Column: Input Cards */}
          <div className="input-stack">
            {/* Now Playing / File Upload Card */}
            <section className="now-playing-card">
              <div className="card-header">
                <span className="icon">🎧</span>
                <h2>File Intelligence</h2>
              </div>

              <div className="song-meta">
                <p className="song-title">{analysis?.filename || (file ? file.name : 'No song selected')}</p>
                {analysis?.insight && <p className="song-insight">✨ {analysis.insight}</p>}
              </div>

              <div className="action-buttons">
                <div className="card-upload-group">
                  <input type="file" id="song-upload-card" onChange={handleFile} hidden />
                  <label htmlFor="song-upload-card" className="btn-file-card">
                    {file ? file.name : 'Choose Song File'}
                  </label>
                  <button className="btn-action upload" onClick={() => analyze('file')} disabled={loading || !file}>
                    {loading ? 'Uploading...' : '↑ Upload Song'}
                  </button>
                </div>

                <button className="btn-action analyze" onClick={() => analyze('file')} disabled={loading || !file}>
                  {loading ? 'Analyzing...' : '● Analyze Song'}
                </button>
              </div>

              {audioUrl && (
                <div className="player-wrapper">
                  <audio controls src={audioUrl}></audio>
                  <div style={{ marginTop: '15px' }}>
                    <button className="btn-dl-box" onClick={downloadFile}>Download MP3</button>
                  </div>
                </div>
              )}
            </section>

            {/* YouTube Input Card */}
            <section className="yt-analysis-card">
              <div className="card-header">
                <span className="icon">📺</span>
                <h2>YouTube Link</h2>
              </div>
              <div className="yt-input-group">
                <input
                  type="text"
                  className="yt-url-input"
                  placeholder="Paste YouTube Link..."
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                />
                <button className="btn-action yt-stream" onClick={() => analyze('stream')} disabled={loading || !url}>
                  {loading ? 'Streaming...' : '✨ Stream & Analyze'}
                </button>
              </div>
            </section>
          </div>

          {/* Right Section: Analysis Grid */}
          <section className="analysis-grid">
            <div className="grid-item"
              style={{
              backgroundImage: `url(${keyGif})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
              }}
            >
              <div className="grid-header">
                <span className="grid-icon">🎹</span>
                <span className="grid-label">Key</span>
              </div>
              <span className="grid-value">{analysis?.key || '---'}</span>
            </div>
            <div className="grid-item"
            style={{
              backgroundImage: `url(${tempoGif})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
              }}>
              <div className="grid-header">
                <span className="grid-icon">⏱</span>
                <span className="grid-label">Tempo</span>
              </div>
              <span className="grid-value">{analysis ? `${Math.round(analysis.bpm)} BPM` : '---'}</span>
            </div>
            <div className="grid-item"
            style={{
              backgroundImage: `url(${moodGif})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
              }}>
              <div className="grid-header">
                <span className="grid-icon">🤩</span>
                <span className="grid-label">Mood</span>
              </div>
              <span className="grid-value">{analysis?.mood || '---'}</span>
            </div>
            <div className="grid-item"
            style={{
              backgroundImage: `url(${notesGif})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
              }}>
              <div className="grid-header">
                <span className="grid-icon">🎵</span>
                <span className="grid-label">Notes</span>
              </div>
              <span className="grid-value">{analysis?.scale || '---'}</span>
            </div>
            <div className="grid-item"
            style={{
              backgroundImage: `url(${chordsGif})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
              }}>
              <div className="grid-header">
                <span className="grid-icon">🎹</span>
                <span className="grid-label">Chord</span>
              </div>
              <span className="grid-value ">
                {(analysis?.chords && (Array.isArray(analysis.chords) ? analysis.chords[0] : analysis.chords.split(/[ ,→]/).filter(Boolean)[0])) || '---'}
              </span>
            </div>
            <div className="grid-item"
            style={{
              backgroundImage: `url(${ragaGif})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
              }}>
              <div className="grid-header">
                <span className="grid-icon">🪘</span>
                <span className="grid-label">IN Raga</span>
              </div>
              <span className="grid-value">{analysis?.raga || 'Unknown (train raga model)'}</span>
            </div>
            {/* additional AI predictions */}
            {analysis?.hf_classification && (
              <div className="grid-item">
                <div className="grid-header">
                  <span className="grid-icon">🤖</span>
                  <span className="grid-label">HF Labels</span>
                </div>
                <span className="grid-value">
                  {Array.isArray(analysis.hf_classification)
                    ? analysis.hf_classification.map(l => l.label).join(', ')
                    : JSON.stringify(analysis.hf_classification)}
                </span>
              </div>
            )}
          </section>
        </div>

        {/* Bottom Section: Library */}
        <section className="library-section">
          <div className="library-header">
            <span className="icon-lib">🎶</span>
            <h3>Your Library</h3>
          </div>
          <div className="search-bar">
            <input
              type="text"
              placeholder="Search song..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <div className="library-list">
            {filteredHistory.length > 0 ? (
              filteredHistory.map((item, i) => (
                <div key={i} className="library-item" onClick={() => {
                  setAnalysis(item);
                  setAudioUrl(`http://localhost:5001/audio/${item.filename}`);
                }}>
                  <span className="lib-song-name">{item.filename}</span>
                </div>
              ))
            ) : (
              <p className="no-songs">No songs found in history</p>
            )}
          </div>
        </section>
      </main>
    </div>
  );
};

export default App;
