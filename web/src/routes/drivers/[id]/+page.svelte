<script lang="ts">
  import { onMount } from 'svelte';
  import { page } from '$app/stores';
  import Alert from '$lib/components/ui/Alert.svelte';
  import Card from '$lib/components/ui/Card.svelte';
  import FollowButton from '$lib/components/FollowButton.svelte';
  import DriverStatsCard from '$lib/components/DriverStatsCard.svelte';
  import KitCard from '$lib/components/KitCard.svelte';
  import NameArt from '$lib/components/NameArt.svelte';
  import Skeleton from '$lib/components/ui/Skeleton.svelte';
  import { ApiError, type DriverIdentity, type DriverResponse, f1Api, identityApi } from '$lib/api';
  import { finishScores } from '$lib/art/record';
  import { auth } from '$lib/stores/auth.svelte';
  import { follows } from '$lib/follow.svelte';
  import { formatLongDate } from '$lib/date';

  let driver = $state<DriverResponse | null>(null);
  // The art (name + kit) is drawn from the driver's latest season. It is an
  // enhancement: a driver with no results keeps the plain heading.
  let identity = $state<DriverIdentity | null>(null);
  const scores = $derived(identity ? finishScores(identity.rounds) : []);
  let loading = $state(true);
  let error = $state<string | null>(null);

  $effect(() => {
    const id = $page.params.id;
    if (!id) return;
    loading = true;
    error = null;
    identity = null;
    identityApi
      .driver(id)
      .then((i) => (identity = i))
      .catch(() => (identity = null));
    f1Api
      .getDriver(id)
      .then((d) => (driver = d))
      .catch((err) => (error = err instanceof ApiError ? err.detail : 'Failed to load driver'))
      .finally(() => (loading = false));
  });

  onMount(() => {
    if (auth.isAuthenticated) follows.hydrate();
  });
</script>

<div class="max-w-3xl mx-auto space-y-6">
  <a href="/drivers" class="text-sm text-primary hover:underline">← All drivers</a>

  {#if loading}
    <Skeleton class="h-32" />
  {:else if error}
    <Alert variant="destructive">{error}</Alert>
  {:else if driver}
    <Card class="p-8">
      <div class="flex items-start justify-between gap-6 flex-wrap">
        <div class="min-w-0 flex-1 basis-80">
          {#if identity}
            <p class="text-xs font-bold text-muted-foreground">
              {driver.given_name}{' · '}{identity.constructor.name}{#if identity.number}{' · '}{identity.number}{/if}
            </p>
            <NameArt name={driver.family_name} {scores} color={identity.constructor.color} />
            <p class="mt-2 text-[10px] font-extrabold uppercase tracking-[0.1em] text-muted-foreground">
              {identity.season} race finishes · heavier and higher is better
            </p>
          {:else}
            <h1 class="text-3xl font-bold tracking-tight">
              {driver.given_name} {driver.family_name}
            </h1>
          {/if}
          <dl class="mt-4 grid grid-cols-2 gap-x-8 gap-y-1 text-sm">
            <dt class="text-muted-foreground">Nationality</dt>
            <dd>{driver.nationality ?? '—'}</dd>
            <dt class="text-muted-foreground">Date of birth</dt>
            <dd>{driver.date_of_birth ? formatLongDate(driver.date_of_birth) : '—'}</dd>
            <dt class="text-muted-foreground">Driver ID</dt>
            <dd class="font-mono text-xs">{driver.driver_id}</dd>
          </dl>
        </div>
        <div class="flex flex-col items-end gap-3">
          <FollowButton kind="driver" id={driver.driver_id} />
          {#if identity}
            <KitCard
              class="w-40"
              side="back"
              color={identity.constructor.color}
              name={driver.family_name}
              label={identity.number != null ? String(identity.number) : (identity.code ?? '')}
              {scores}
              alt="{identity.name}, {identity.constructor.name}{identity.number != null ? `, number ${identity.number}` : ''}"
            />
          {/if}
        </div>
      </div>
    </Card>

    <DriverStatsCard driverId={driver.driver_id} />
  {/if}
</div>
