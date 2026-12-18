// src/components/PreviewPane.jsx
import { Box, Typography, Button } from '@mui/material';
import { API_ORIGIN } from '../services/api';

export const PreviewPane = ({ result }) => {
  const videoUrl = `${API_ORIGIN}${result.video_url}`;
  const duration = result.segments.reduce((total, seg) => total + (seg.end - seg.start), 0);

  return (
    <Box sx={{ textAlign: 'center', p: 4 }}>
      <Typography variant="h5" gutterBottom>
        Video Generated Successfully!
      </Typography>
      <Typography variant="body1" sx={{ mb: 2 }}>
        Duration: {duration}s
      </Typography>
      <video src={videoUrl} controls style={{ width: '100%', borderRadius: 8 }} />
      <Button
        variant="contained"
        size="large"
        sx={{ mt: 2 }}
        onClick={() => window.open(videoUrl, '_blank')}
      >
        Open Video
      </Button>
    </Box>
  );
};
