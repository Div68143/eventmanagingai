import { useQuery } from '@tanstack/react-query';
import { useSupabase } from '../lib/supabase-provider';

export default function EventsPage() {
  const { supabase } = useSupabase();
  
  const { data: events, isLoading } = useQuery({
    queryKey: ['events'],
    queryFn: async () => {
      const { data, error } = await supabase
        .from('events')
        .select('*')
        .order('start_time', { ascending: true });
        
      if (error) throw error;
      return data;
    },
  });

  if (isLoading) {
    return <div>Loading events...</div>;
  }

  return (
    <div className="bg-white shadow sm:rounded-lg">
      <div className="px-4 py-5 sm:p-6">
        <h2 className="text-2xl font-bold mb-6">Upcoming Events</h2>
        <div className="space-y-4">
          {events?.map((event) => (
            <div
              key={event.id}
              className="border rounded-lg p-4 hover:bg-gray-50"
            >
              <h3 className="text-lg font-semibold">{event.title}</h3>
              <p className="text-gray-600">{event.description}</p>
              <div className="mt-2 text-sm text-gray-500">
                {new Date(event.start_time).toLocaleString()}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}