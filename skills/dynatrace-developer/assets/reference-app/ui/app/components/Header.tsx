// ui/app/components/Header.tsx
import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { AppHeader, HelpMenu } from '@dynatrace/strato-components/layouts';

const PAGES = [
  { path: '/logs', label: 'Logs' },
  { path: '/status', label: 'Service status' },
];

export const Header = () => {
  const { pathname, search } = useLocation();
  return (
    <AppHeader>
      <AppHeader.Navigation>
        {/* Keep `search` so the selected timeframe survives navigation. */}
        <AppHeader.Logo as={Link} to={{ pathname: '/', search }} />
        {PAGES.map(({ path, label }) => (
          <AppHeader.NavigationItem key={path} as={Link} to={{ pathname: path, search }} isSelected={pathname === path}>
            {label}
          </AppHeader.NavigationItem>
        ))}
      </AppHeader.Navigation>
      <AppHeader.Menus>
        <HelpMenu entries={{ whatsNew: 'default', about: 'default' }} />
      </AppHeader.Menus>
    </AppHeader>
  );
};
