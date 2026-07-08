/**
 * hcpSlice — HCP directory with search.
 */
import { createAsyncThunk, createSlice, type PayloadAction } from '@reduxjs/toolkit';
import { hcpService } from '../../services/hcpService';
import { extractErrorMessage } from '../../services/api';
import type { HCPWithStats } from '../../types';

export interface HCPState {
  items: HCPWithStats[];
  loading: boolean;
  error: string | null;
  search: string;
}

const initialState: HCPState = {
  items: [],
  loading: false,
  error: null,
  search: '',
};

export const fetchHCPs = createAsyncThunk<HCPWithStats[], string | undefined, { rejectValue: string }>(
  'hcp/fetchAll',
  async (search, { rejectWithValue }) => {
    try {
      return await hcpService.list(search);
    } catch (err) {
      return rejectWithValue(extractErrorMessage(err));
    }
  },
);

const hcpSlice = createSlice({
  name: 'hcp',
  initialState,
  reducers: {
    setHCPSearch(state, action: PayloadAction<string>) {
      state.search = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHCPs.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchHCPs.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload;
      })
      .addCase(fetchHCPs.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload ?? 'Failed to load HCPs';
      });
  },
});

export const { setHCPSearch } = hcpSlice.actions;
export default hcpSlice.reducer;
