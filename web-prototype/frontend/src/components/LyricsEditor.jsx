import { useState, useEffect } from 'react';
import { 
  Box, 
  TextField, 
  Button, 
  Typography,
  IconButton
} from '@mui/material';
import { Add, Delete } from '@mui/icons-material';

export const LyricsEditor = ({ duration, onLyricsUpdate }) => {
  const [lyrics, setLyrics] = useState([{ text: '', start: 0, end: 5 }]);

  const handleAddLine = () => {
    const lastEnd = lyrics.length > 0 ? lyrics[lyrics.length - 1].end : 0;
    setLyrics([...lyrics, { text: '', start: lastEnd, end: lastEnd + 5 }]);
  };

  const handleRemoveLine = (index) => {
    const updated = [...lyrics];
    updated.splice(index, 1);
    setLyrics(updated);
  };

  const handleTextChange = (index, value) => {
    setLyrics(lyrics.map((line, i) => (i === index ? { ...line, text: value } : line)));
  };

  const handleTimeChange = (index, field, value) => {
    const updated = lyrics.map((line, i) => (i === index ? { ...line, [field]: Number(value) } : line));
    
    // Ensure start/end times are logical
    if (field === 'start' && updated[index].end < updated[index].start) {
      updated[index].end = updated[index].start + 1;
    }
    if (field === 'end' && updated[index].start > updated[index].end) {
      updated[index].start = updated[index].end - 1;
    }
    
    setLyrics(updated);
  };

  useEffect(() => {
    onLyricsUpdate(lyrics);
  }, [lyrics, onLyricsUpdate]);

  return (
    <Box sx={{ mt: 3 }}>
      <Typography variant="h6" gutterBottom>
        Lyrics with Timestamps
      </Typography>
      
      {lyrics.map((line, index) => (
        <Box key={index} sx={{ mb: 2, display: 'flex', gap: 2, alignItems: 'center' }}>
          <TextField
            label="Text"
            value={line.text}
            onChange={(e) => handleTextChange(index, e.target.value)}
            fullWidth
          />
          <TextField
            label="Start (sec)"
            type="number"
            value={line.start}
            onChange={(e) => handleTimeChange(index, 'start', e.target.value)}
            sx={{ width: 120 }}
          />
          <TextField
            label="End (sec)"
            type="number"
            value={line.end}
            onChange={(e) => handleTimeChange(index, 'end', e.target.value)}
            sx={{ width: 120 }}
          />
          <IconButton onClick={() => handleRemoveLine(index)}>
            <Delete color="error" />
          </IconButton>
        </Box>
      ))}
      
      <Button 
        startIcon={<Add />} 
        onClick={handleAddLine}
        variant="outlined"
        sx={{ mt: 1 }}
      >
        Add Line
      </Button>
    </Box>
  );
};