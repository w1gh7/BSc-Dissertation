import { useState } from 'react';
import { Box, Typography, CircularProgress } from '@mui/material';
import { UploadArea } from '../components/UploadArea';
import { uploadMP3 } from '../services/api';

export const UploadPage = ({ onUploadComplete }) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleFileUpload = async (file) => {
    setIsLoading(true);
    setError(null);
    
    try {
      const result = await uploadMP3(file);
      if (result.status === 'success') {
        onUploadComplete(result);
      } else {
        setError(result.error || 'Upload failed');
      }
    } catch (err) {
      setError('Network error occurred');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Box sx={{ p: 4, textAlign: 'center' }}>
      <Typography variant="h4" gutterBottom>
        Upload Your MP3
      </Typography>
      <Typography variant="body1" color="text.secondary" sx={{ mb: 4 }}>
        Start by uploading your song file
      </Typography>
      
      <UploadArea onFileSelect={handleFileUpload} accept=".mp3" />
      
      {isLoading && <CircularProgress sx={{ mt: 3 }} />}
      {error && (
        <Typography color="error" sx={{ mt: 2 }}>
          {error}
        </Typography>
      )}
    </Box>
  );
};