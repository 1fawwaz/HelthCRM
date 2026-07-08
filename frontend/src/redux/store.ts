import { configureStore } from '@reduxjs/toolkit';
import authReducer from './slices/authSlice';
import chatReducer from './slices/chatSlice';
import interactionReducer from './slices/interactionSlice';
import hcpReducer from './slices/hcpSlice';
import followUpReducer from './slices/followUpSlice';
import uiReducer from './slices/uiSlice';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    chat: chatReducer,
    interaction: interactionReducer,
    hcp: hcpReducer,
    followUp: followUpReducer,
    ui: uiReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
