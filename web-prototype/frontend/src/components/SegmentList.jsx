// src/components/SegmentList.jsx
import { Box, Typography, Paper, Divider } from '@mui/material';

export const SegmentList = ({ lyrics, settings }) => {
  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Video Segments Preview
      </Typography>
      <Divider sx={{ mb: 2 }} />
      
      {lyrics.map((lyric, index) => (
        <Box key={index} sx={{ mb: 2 }}>
          <Typography variant="subtitle2">
            {lyric.text} ({lyric.start}s - {lyric.end}s)
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Style: {settings.genre}, {settings.tone}
          </Typography>
        </Box>
      ))}
    </Paper>
  );
};