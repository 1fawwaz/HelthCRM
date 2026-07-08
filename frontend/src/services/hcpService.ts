import { api } from './api';
import type { HCPWithStats } from '../types';

export const hcpService = {
  async list(search?: string): Promise<HCPWithStats[]> {
    const { data } = await api.get<HCPWithStats[]>('/hcp', {
      params: search ? { search } : undefined,
    });
    return data;
  },

};
