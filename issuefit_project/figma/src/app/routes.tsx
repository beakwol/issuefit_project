import { createBrowserRouter } from 'react-router';
import { MainPage } from './pages/MainPage';
import { IssuePage } from './pages/IssuePage';

export const router = createBrowserRouter([
  {
    path: '/',
    Component: MainPage,
  },
  {
    path: '/issue/:id',
    Component: IssuePage,
  },
]);
