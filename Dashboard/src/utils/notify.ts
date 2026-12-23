import { notifications } from '@mantine/notifications';
import { errorMessage } from '../api/client';

export const notifyError = (title: string, error?: unknown) =>
  notifications.show({
    color: 'red',
    title,
    message: error === undefined ? undefined : errorMessage(error),
    autoClose: 8000,
  });

export const notifySuccess = (message: string, title?: string) =>
  notifications.show({ color: 'green', title, message });

export const notifyWarning = (message: string, title?: string) =>
  notifications.show({ color: 'yellow', title, message });
