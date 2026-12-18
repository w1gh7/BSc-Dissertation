export const API_ORIGIN = process.env.REACT_APP_API_ORIGIN || 'http://localhost:5000';
const API_URL = `${API_ORIGIN}/api`;

export const uploadMP3 = async (file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_URL}/upload-mp3`, {
    method: 'POST',
    body: formData
  });
  return response.json();
};

export const generateVideo = async (data) => {
  const response = await fetch(`${API_URL}/generate-video`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(data)
  });
  return response.json();
};
