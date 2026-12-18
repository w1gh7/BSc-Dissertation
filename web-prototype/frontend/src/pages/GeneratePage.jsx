import { useState } from 'react';
import { 
  Box, 
  Button, 
  Typography, 
  TextField, 
  Grid,
  CircularProgress,
  Paper
} from '@mui/material';
import { LyricsEditor } from '../components/LyricsEditor';
import { SegmentList } from '../components/SegmentList';
import { PreviewPane } from '../components/PreviewPane';
import { generateVideo } from '../services/api';

export const GeneratePage = ({ mp3Data, onBack }) => {
  const [lyrics, setLyrics] = useState([]);
  const [settings, setSettings] = useState({
    genre: 'pop',
    tone: 'energetic',
    theme: 'love',
    visualStyle: 'cinematic'
  });
  const [isGenerating, setIsGenerating] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleGenerate = async () => {
    setIsGenerating(true);
    setError(null);
    
    try {
      const response = await generateVideo({
        mp3_filename: mp3Data.filename,
        lyrics,
        settings
      });
      
      if (response.status === 'success') {
        setResult(response);
      } else {
        setError(response.error || 'Generation failed');
      }
    } catch (err) {
      setError('Network error occurred');
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      <Button onClick={onBack} sx={{ mb: 3 }}>
        ← Back to Upload
      </Button>
      
      <Typography variant="h4" gutterBottom>
        Create Your Music Video
      </Typography>
      
      <Grid container spacing={4}>
        <Grid size={{ xs: 12, md: 6 }}>
          <Paper sx={{ p: 3, mb: 3 }}>
            <Typography variant="h6" gutterBottom>
              Video Settings
            </Typography>
            
            <Grid container spacing={2}>
              <Grid size={6}>
                <TextField
                  label="Genre"
                  value={settings.genre}
                  onChange={(e) => setSettings({...settings, genre: e.target.value})}
                  fullWidth
                />
              </Grid>
              <Grid size={6}>
                <TextField
                  label="Tone"
                  value={settings.tone}
                  onChange={(e) => setSettings({...settings, tone: e.target.value})}
                  fullWidth
                />
              </Grid>
              <Grid size={6}>
                <TextField
                  label="Theme"
                  value={settings.theme}
                  onChange={(e) => setSettings({...settings, theme: e.target.value})}
                  fullWidth
                />
              </Grid>
              <Grid size={6}>
                <TextField
                  label="Visual Style"
                  value={settings.visualStyle}
                  onChange={(e) => setSettings({...settings, visualStyle: e.target.value})}
                  fullWidth
                />
              </Grid>
            </Grid>
          </Paper>
          
          <LyricsEditor 
            duration={mp3Data.duration} 
            onLyricsUpdate={setLyrics} 
          />
          
          <Button
            variant="contained"
            size="large"
            onClick={handleGenerate}
            disabled={isGenerating || lyrics.length === 0}
            sx={{ mt: 3 }}
            fullWidth
          >
            {isGenerating ? (
              <CircularProgress size={24} color="inherit" />
            ) : (
              'Generate Video'
            )}
          </Button>
          
          {error && (
            <Typography color="error" sx={{ mt: 2 }}>
              {error}
            </Typography>
          )}
        </Grid>
        
        <Grid size={{ xs: 12, md: 6 }}>
          {result ? (
            <PreviewPane result={result} />
          ) : (
            <SegmentList lyrics={lyrics} settings={settings} />
          )}
        </Grid>
      </Grid>
    </Box>
  );
};