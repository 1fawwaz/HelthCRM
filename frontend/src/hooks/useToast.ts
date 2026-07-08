/**
 * Small convenience wrapper for firing toasts from components.
 */
import { useCallback } from 'react';
import { useAppDispatch } from './redux';
import { addToast } from '../redux/slices/uiSlice';

export function useToast() {
  const dispatch = useAppDispatch();
  return useCallback(
    (type: 'success' | 'error' | 'info', message: string) => {
      dispatch(addToast(type, message));
    },
    [dispatch],
  );
}
