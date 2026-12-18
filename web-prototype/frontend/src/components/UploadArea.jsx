// src/components/UploadArea.jsx
import { useCallback } from 'react';
import { Box, Typography, Button } from '@mui/material';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';

export const UploadArea = ({ onFileSelect, accept }) => {
  const handleFileChange = useCallback((e) => {
    if (e.target.files && e.target.files[0]) {
      onFileSelect(e.target.files[0]);
    }
  }, [onFileSelect]);

  return (
    <Box
      sx={{
        border: '2px dashed',
        borderColor: 'primary.main',
        borderRadius: 2,
        p: 4,
        textAlign: 'center'
      }}
    >
      <CloudUploadIcon sx={{ fontSize: 48, mb: 2 }} />
      <Typography variant="h6" gutterBottom>
        Drag and drop your MP3 file here
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        or
      </Typography>
      <Button variant="contained" component="label">
        Select File
        <input
          type="file"
          hidden
          accept={accept}
          onChange={handleFileChange}
        />
      </Button>
    </Box>
  );
};