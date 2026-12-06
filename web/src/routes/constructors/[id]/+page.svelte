<script lang="ts">
  import { onMount } from 'svelte';
  import { page } from '$app/stores';
  import Alert from '$lib/components/ui/Alert.svelte';
  import Card from '$lib/components/ui/Card.svelte';
  import FollowButton from '$lib/components/FollowButton.svelte';
  import KitCard from '$lib/components/KitCard.svelte';
  import NameArt from '$lib/components/NameArt.svelte';
  import Skeleton from '$lib/components/ui/Skeleton.svelte';
  import { ApiError, type ConstructorIdentity, type ConstructorResponse, f1Api, identityApi } from '$lib/api';
  import { teamCode, teamScores } from '$lib/art/record';
  import { auth } from '$lib/stores/auth.svelte';
  import { follows } from '$lib/follow.svelte';

  let constructor = $state<ConstructorResponse | null>(null);
  // The art (name + kit) is drawn from the team's latest season; a team with
  // no results keeps the plain heading.
  let identity = $state<ConstructorIdentity | null>(null);
  const scores = $derived(identity ? teamScores(identity.rounds) : []);
  let loading = $state(true);
  let error = $state<string | null>(null);

  $effect(() => {
    const id = $page.params.id;
    if (!id) return;
    loading = true;
    error = null;
    identity = null;
    identityApi
      .constructor(id)
      .then((i) => (identity = i))
      .catch(() => (identity = null));
    f1Api
      .getConstructor(id)
      .then((c) => (constructor = c))
      .catch(
        (err) => (error = err instanceof ApiError ? err.detail : 'Failed to load constructor')
      )
      .finally(() => (loading = false));
  });

  onMount(() => {
    if (auth.isAuthenticated) follows.hydrate();
  });
</script>

<div class="max-w-3xl mx-auto space-y-6">
  <a href="/constructors" class="text-sm text-primary hover:underline">← All teams</a>

  {#if loading}
    <Skeleton class="h-32" />
  {:else if error}
    <Alert variant="destructive">{error}</Alert>
  {:else if constructor}
    <Card class="p-8">
      <div class="flex items-start justify-between gap-6 flex-wrap">
        <div class="min-w-0 flex-1 basis-80">
          {#if identity}
            <p class="text-xs font-bold text-muted-foreground">
              Team{#each identity.drivers as d (d.driver_id)}{' · '}<a class="hover:underline" href="/drivers/{d.driver_id}">{d.code ?? d.name}</a>{/each}
            </p>
            <NameArt name={constructor.name} {scores} color={identity.color} />
            <p class="mt-2 text-[10px] font-extrabold uppercase tracking-[0.1em] text-muted-foreground">
              {identity.season} team points · heavier and higher is better
            </p>
          {:else}
            <h1 class="text-3xl font-bold tracking-tight">{constructor.name}</h1>
          {/if}
          <dl class="mt-4 grid grid-cols-2 gap-x-8 gap-y-1 text-sm">
            <dt class="text-muted-foreground">Nationality</dt>
            <dd>{constructor.nationality ?? '—'}</dd>
            <dt class="text-muted-foreground">Constructor ID</dt>
            <dd class="font-mono text-xs">{constructor.constructor_id}</dd>
          </dl>
        </div>
        <div class="flex flex-col items-end gap-3">
          <FollowButton kind="constructor" id={constructor.constructor_id} />
          {#if identity}
            <KitCard
              class="w-40"
              side="front"
              color={identity.color}
              label={teamCode(constructor.name)}
              {scores}
              alt="{constructor.name} team kit"
            />
          {/if}
        </div>
      </div>
    </Card>
  {/if}
</div>
