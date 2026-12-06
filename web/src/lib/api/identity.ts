/** Season identity endpoints — the data the avatar art draws (backend services/identity.py). */

import { apiFetch } from './client';

export interface IdentityConstructor { constructor_id: string; name: string; color: string | null; }
export interface DriverRound { round: number; position: number | null; classified: boolean; points: number; }
export interface DriverIdentity {
  driver_id: string; name: string; family_name: string; season: number;
  code: string | null; number: number | null;
  constructor: IdentityConstructor; rounds: DriverRound[];
}

export interface IdentityDriver { driver_id: string; name: string; code: string | null; number: number | null; }
export interface ConstructorRound { round: number; points: number; }
export interface ConstructorIdentity {
  constructor_id: string; name: string; season: number; color: string | null;
  drivers: IdentityDriver[]; rounds: ConstructorRound[];
}

export const identityApi = {
  /** Omit `season` for the latest season the driver has results in. */
  driver(driverId: string, season?: number): Promise<DriverIdentity> {
    return apiFetch(`/api/v1/f1/drivers/${driverId}/identity`, { query: { season }, skipAuth: true });
  },
  constructor(constructorId: string, season?: number): Promise<ConstructorIdentity> {
    return apiFetch(`/api/v1/f1/constructors/${constructorId}/identity`, { query: { season }, skipAuth: true });
  }
};
