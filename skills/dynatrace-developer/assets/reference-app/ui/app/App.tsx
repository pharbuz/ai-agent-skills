// ui/app/App.tsx
import React, { lazy, Suspense } from 'react';
import { Route, Routes } from 'react-router-dom';
import { EmptyState, SkeletonText } from '@dynatrace/strato-components/content';
import { PageLayout } from '@dynatrace/strato-components/layouts';
import { Header } from './components/Header';
import { Overview } from './pages/Overview';

// Split routes that are not needed for the first paint.
const Logs = lazy(() => import('./pages/Logs').then((module) => ({ default: module.Logs })));
const Status = lazy(() => import('./pages/Status').then((module) => ({ default: module.Status })));

export const App = () => (
  <PageLayout>
    <PageLayout.Header>
      <Header />
    </PageLayout.Header>
    <PageLayout.Content>
      <Suspense fallback={<SkeletonText lines={5} />}>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/logs" element={<Logs />} />
          <Route path="/status" element={<Status />} />
          <Route
            path="*"
            element={
              <EmptyState preset="something-missing">
                <EmptyState.Title>Page not found</EmptyState.Title>
              </EmptyState>
            }
          />
        </Routes>
      </Suspense>
    </PageLayout.Content>
  </PageLayout>
);
