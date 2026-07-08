/**
 * chatSlice — AI assistant conversation state.
 *
 * sendChatMessage is the pivotal thunk: it posts to /chat, then dispatches
 * interactionSlice.applyFormPatch so AI-extracted fields flow straight into
 * the shared form draft, and surfaces validation errors via toasts.
 */
import { createAsyncThunk, createSlice, nanoid, type PayloadAction } from '@reduxjs/toolkit';
import { chatService } from '../../services/chatService';
import { extractErrorMessage } from '../../services/api';
import type { ChatMessage, ChatResponse } from '../../types';
import { applyFormPatch } from './interactionSlice';
import { addToast } from './uiSlice';
import type { RootState } from '../store';

export interface ChatState {
  sessionId: string;
  messages: ChatMessage[];
  sending: boolean;
  error: string | null;
}

const initialState: ChatState = {
  sessionId: `session-${nanoid(10)}`,
  messages: [
    {
      id: nanoid(),
      role: 'assistant',
      content:
        "Hi! I'm your AI assistant. Describe an HCP interaction in plain language — for example: \"Met Dr. Sharma today at City General, discussed Cardiozen, left 5 samples, she was positive, follow up in two weeks\" — and I'll fill in the form for you. You can also ask me about visit history, schedule follow-ups, or request sales insights.",
      createdAt: new Date().toISOString(),
    },
  ],
  sending: false,
  error: null,
};

export const sendChatMessage = createAsyncThunk<
  ChatResponse,
  string,
  { state: RootState; rejectValue: string }
>('chat/send', async (message, { getState, dispatch, rejectWithValue }) => {
  const state = getState();
  try {
    const response = await chatService.send({
      session_id: state.chat.sessionId,
      message,
      current_interaction_id: state.interaction.currentInteractionId,
      current_hcp_id: state.interaction.currentHcpId,
    });

    // Push AI-extracted fields into the shared form draft.
    if (response.form_patch) {
      dispatch(
        applyFormPatch({
          patch: response.form_patch,
          interactionId: response.form_patch.id ?? response.interaction?.id ?? null,
          confidence: response.confidence,
        }),
      );
    }

    if (response.validation_errors.length > 0) {
      dispatch(addToast('error', response.validation_errors.join(' ')));
    } else if (response.tools_used.length > 0) {
      dispatch(addToast('success', `AI ran ${response.tools_used.map((t) => t.tool_name).join(', ')}`));
    }

    return response;
  } catch (err) {
    const msg = extractErrorMessage(err);
    dispatch(addToast('error', msg));
    return rejectWithValue(msg);
  }
});

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    resetConversation(state) {
      state.sessionId = `session-${nanoid(10)}`;
      state.messages = initialState.messages.map((m) => ({ ...m, id: nanoid() }));
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state, action) => {
        state.sending = true;
        state.error = null;
        state.messages.push({
          id: nanoid(),
          role: 'user',
          content: action.meta.arg,
          createdAt: new Date().toISOString(),
        });
      })
      .addCase(sendChatMessage.fulfilled, (state, action: PayloadAction<ChatResponse>) => {
        state.sending = false;
        state.messages.push({
          id: nanoid(),
          role: 'assistant',
          content: action.payload.reply,
          toolsUsed: action.payload.tools_used,
          confidence: action.payload.confidence,
          isTyping: true, // triggers the typewriter animation in ChatPanel
          createdAt: action.payload.created_at,
        });
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.sending = false;
        state.error = action.payload ?? 'Failed to send message';
        state.messages.push({
          id: nanoid(),
          role: 'assistant',
          content:
            action.payload ??
            'Sorry, something went wrong reaching the AI service. You can keep using the manual form on the left.',
          createdAt: new Date().toISOString(),
        });
      });
  },
});

export const { resetConversation } = chatSlice.actions;
export default chatSlice.reducer;
