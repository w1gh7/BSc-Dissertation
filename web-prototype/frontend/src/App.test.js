import { render, screen } from '@testing-library/react';
import { App } from './App';

test('renders the upload step', () => {
  render(<App />);
  expect(screen.getByText(/upload your mp3/i)).toBeInTheDocument();
});
