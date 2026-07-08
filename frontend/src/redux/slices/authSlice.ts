/**
 * authSlice — represents the signed-in field representative.
 *
 * The assignment does not include a login flow, so this slice holds a static
 * demo rep profile consumed by the layout; a real auth flow (JWT login
 * thunk, token refresh) can replace the initialState without changing
 * consumers.
 */
import { createSlice } from '@reduxjs/toolkit';

export interface AuthState {
  isAuthenticated: boolean;
  user: {
    id: string;
    name: string;
    role: string;
    territory: string;
  } | null;
}

const initialState: AuthState = {
  isAuthenticated: true,
  user: {
    id: 'rep-001',
    name: 'Alex Morgan',
    role: 'Field Representative',
    territory: 'Northeast',
  },
};

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {},
});

export default authSlice.reducer;
