import { api } from './api';
import type { FollowUpStatus, FollowUpWithContext } from '../types';

export const followUpService = {
  async list(status?: FollowUpStatus): Promise<FollowUpWithContext[]> {
    const { data } = await api.get<FollowUpWithContext[]>('/followups', {
      params: status ? { status } : undefined,
    });
    return data;
  },

  async updateStatus(id: string, status: FollowUpStatus): Promise<FollowUpWithContext> {
    const { data } = await api.put<FollowUpWithContext>(`/followups/${id}`, { status });
    return data;
  },
};
