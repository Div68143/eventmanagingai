import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout from './components/Layout';
import EventsPage from './pages/EventsPage';
import CreateEventPage from './pages/CreateEventPage';
import { SupabaseProvider } from './lib/supabase-provider';

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <SupabaseProvider>
        <Router>
          <Layout>
            <Routes>
              <Route path="/" element={<EventsPage />} />
              <Route path="/create" element={<CreateEventPage />} />
            </Routes>
          </Layout>
        </Router>
      </SupabaseProvider>
    </QueryClientProvider>
  );
}

export default App;