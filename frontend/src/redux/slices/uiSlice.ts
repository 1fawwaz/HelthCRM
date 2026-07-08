/**
 * uiSlice — toast notifications and cross-cutting UI state.
 */
import { createSlice, nanoid, type PayloadAction } from '@reduxjs/toolkit';
import type { Toast } from '../../types';

export interface UIState {
  toasts: Toast[];
}

const initialState: UIState = {
  toasts: [],
};

const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    addToast: {
      reducer(state, action: PayloadAction<Toast>) {
        state.toasts.push(action.payload);
      },
      prepare(type: Toast['type'], message: string) {
        return { payload: { id: nanoid(), type, message } };
      },
    },
    removeToast(state, action: PayloadAction<string>) {
      state.toasts = state.toasts.filter((t) => t.id !== action.payload);
    },
  },
});

export const { addToast, removeToast } = uiSlice.actions;
export default uiSlice.reducer;
