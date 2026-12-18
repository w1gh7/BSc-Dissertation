import { useState } from 'react';
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { theme } from './theme';
import { UploadPage } from './pages/UploadPage';
import { GeneratePage } from './pages/GeneratePage';

export function App() {
  const [mp3Data, setMp3Data] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [generatedVideo, setGeneratedVideo] = useState(null);

  // Full feature handler for MP3 upload
  const handleUploadComplete = (data) => {
    setMp3Data(data);
    setError(null);
  };

  // Full feature handler for video generation
  const handleGenerateVideo = async (lyricsData, settings) => {
    setLoading(true);
    setError(null);
    
    try {
      // Simulate API call delay
      await new Promise(resolve => setTimeout(resolve, 1500));
      
      // In a real app, this would call your backend API
      const mockResult = {
        status: 'success',
        videoUrl: 'placeholder.mp4',
        segments: lyricsData.map((lyric, i) => ({
          ...lyric,
          videoPath: `segment_${i}.mp4`,
          previewImage: `preview_${i}.jpg`
        }))
      };
      
      setGeneratedVideo(mockResult);
    } catch (err) {
      setError('Failed to generate video');
    } finally {
      setLoading(false);
    }
  };

  // Reset the entire flow
  const handleReset = () => {
    setMp3Data(null);
    setGeneratedVideo(null);
    setError(null);
  };

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <div style={{ 
        minHeight: '100vh',
        backgroundColor: theme.palette.background.default,
        padding: theme.spacing(2)
      }}>
        {/* Error Display */}
        {error && (
          <div style={{ 
            padding: '16px', 
            backgroundColor: theme.palette.error.light,
            color: theme.palette.error.contrastText,
            marginBottom: '16px',
            borderRadius: '4px'
          }}>
            {error}
          </div>
        )}

        {/* Loading Indicator */}
        {loading && (
          <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: 'rgba(0,0,0,0.5)',
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            zIndex: 1000
          }}>
            <div style={{
              backgroundColor: 'white',
              padding: '32px',
              borderRadius: '8px'
            }}>
              Generating video... Please wait
            </div>
          </div>
        )}

        {/* Main Application Flow */}
        {!mp3Data ? (
          <UploadPage 
            onUploadComplete={handleUploadComplete} 
            onError={setError}
          />
        ) : generatedVideo ? (
          <GeneratePage 
            mp3Data={mp3Data}
            generatedVideo={generatedVideo}
            onBack={handleReset}
            onRegenerate={handleGenerateVideo}
          />
        ) : (
          <GeneratePage 
            mp3Data={mp3Data}
            onBack={() => setMp3Data(null)}
            onGenerate={handleGenerateVideo}
          />
        )}
      </div>
    </ThemeProvider>
  );
}