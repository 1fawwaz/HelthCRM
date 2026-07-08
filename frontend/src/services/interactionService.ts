import { api } from './api';
import type {
  InteractionCreatePayload,
  InteractionUpdatePayload,
  InteractionWithHCP,
} from '../types';

export interface InteractionFilters {
  hcp_id?: string;
  interaction_type?: string;
  sentiment?: string;
  date_from?: string;
  date_to?: string;
}

export const interactionService = {
  async list(filters?: InteractionFilters): Promise<InteractionWithHCP[]> {
    const { data } = await api.get<InteractionWithHCP[]>('/interaction', {
      params: filters,
    });
    return data;
  },


  async create(payload: InteractionCreatePayload): Promise<InteractionWithHCP> {
    const { data } = await api.post<InteractionWithHCP>('/interaction', payload);
    return data;
  },

  async update(id: string, payload: InteractionUpdatePayload): Promise<InteractionWithHCP> {
    const { data } = await api.put<InteractionWithHCP>(`/interaction/${id}`, payload);
    return data;
  },

};
