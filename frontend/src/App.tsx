/**
 * App — route table. All pages render inside the AppLayout shell.
 */
import { Route, Routes } from 'react-router-dom';
import { AppLayout } from './layouts/AppLayout';
import { LogInteractionPage } from './pages/LogInteractionPage';
import { InteractionsPage } from './pages/InteractionsPage';
import { HCPsPage } from './pages/HCPsPage';
import { FollowUpsPage } from './pages/FollowUpsPage';

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<LogInteractionPage />} />
        <Route path="interactions" element={<InteractionsPage />} />
        <Route path="hcps" element={<HCPsPage />} />
        <Route path="followups" element={<FollowUpsPage />} />
      </Route>
    </Routes>
  );
}
