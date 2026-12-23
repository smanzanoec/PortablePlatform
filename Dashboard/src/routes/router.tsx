import { createBrowserRouter, Outlet } from 'react-router-dom';
import { AppShell } from '@mantine/core';
import Home from '../pages/Home';
import ExperimentHistory from '../pages/ExperimentHistory';
import RunExperiment from '../pages/RunExperiment';
import ExperimentDetails from '../pages/ExperimentDetails';
import Visualizer from '../pages/Visualizer';
import Operations from '../pages/Operations';
import XDLController from '../pages/operations/XDLController';
import ChemputerAPI from '../pages/operations/ChemputerAPI';
import SerialLabware from '../pages/operations/SerialLabware';
import CreateExperiment from '../pages/CreateExperiment';
import RecipeManager from '../pages/RecipeManager';

const Layout = () => {
  return (
    <AppShell padding="md">
      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
};

export const router = createBrowserRouter([
  {
    path: '/',
    element: <Layout />,
    children: [
      {
        index: true,
        element: <Home />,
      },
      {
        path: 'history',
        element: <ExperimentHistory />,
      },
      {
        path: 'visualizer',
        element: <Visualizer />,
      },
      {
        path: 'run',
        element: <RunExperiment />,
      },
      {
        path: 'create',
        element: <CreateExperiment />,
      },
      {
        path: 'experiments/:id',
        element: <ExperimentDetails />,
      },
      {
        path: 'operations',
        element: <Operations />,
      },
      {
        path: 'operations/xdl',
        element: <XDLController />,
      },
      {
        path: 'operations/chemputer',
        element: <ChemputerAPI />,
      },
      {
        path: 'operations/serial',
        element: <SerialLabware />,
      },
      {
        path: 'recipes/manage',
        element: <RecipeManager />,
      },
    ],
  },
]);
