/**
 * followUpSlice — follow-up reminders/tasks list.
 */
import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { followUpService } from '../../services/followUpService';
import { extractErrorMessage } from '../../services/api';
import type { FollowUpStatus, FollowUpWithContext } from '../../types';

export interface FollowUpState {
  items: FollowUpWithContext[];
  loading: boolean;
  error: string | null;
}

const initialState: FollowUpState = {
  items: [],
  loading: false,
  error: null,
};

export const fetchFollowUps = createAsyncThunk<
  FollowUpWithContext[],
  FollowUpStatus | undefined,
  { rejectValue: string }
>('followUp/fetchAll', async (status, { rejectWithValue }) => {
  try {
    return await followUpService.list(status);
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err));
  }
});

export const updateFollowUpStatus = createAsyncThunk<
  FollowUpWithContext,
  { id: string; status: FollowUpStatus },
  { rejectValue: string }
>('followUp/updateStatus', async ({ id, status }, { rejectWithValue }) => {
  try {
    return await followUpService.updateStatus(id, status);
  } catch (err) {
    return rejectWithValue(extractErrorMessage(err));
  }
});

const followUpSlice = createSlice({
  name: 'followUp',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchFollowUps.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchFollowUps.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload;
      })
      .addCase(fetchFollowUps.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload ?? 'Failed to load follow-ups';
      })
      .addCase(updateFollowUpStatus.fulfilled, (state, action) => {
        const idx = state.items.findIndex((f) => f.id === action.payload.id);
        if (idx !== -1) state.items[idx] = action.payload;
      });
  },
});

export default followUpSlice.reducer;
