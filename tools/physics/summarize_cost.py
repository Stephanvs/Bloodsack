"""Summarize cycle observations and separate, deterministic work counts.

No wall-time-to-cycle conversion or counterfactual speed claim is made here.
"""
import argparse
import json
from pathlib import Path
import statistics as stats

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--stages', type=Path, required=True)
p.add_argument('--counts', type=Path, required=True)
p.add_argument('--detail', type=Path, required=True)
p.add_argument('--calibration', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
stage, count, detail, calibration = [json.loads(path.read_text(encoding='utf-8'))
                                    for path in [a.stages, a.counts, a.detail, a.calibration]]
STAGES = ['pairs', 'narrow', 'prepare', 'solve', 'move', 'rest']
COUNTERS = {
    0: 'broad_candidates_reported', 1: 'persistent_pair_visits', 2: 'bounds_rejects',
    3: 'positive_pairs_carried', 4: 'empty_pairs_carried', 5: 'full_pair_refreshes',
    6: 'refreshes_with_old_manifold', 7: 'old_refresh_surface_motion_le_3mm',
    8: 'old_refresh_surface_motion_le_10mm', 9: 'old_refresh_surface_motion_le_50mm',
    10: 'manifolds_carried', 11: 'manifolds_rebuilt', 12: 'points_rebuilt',
    13: 'manifolds_present', 14: 'points_present', 15: 'contact_batches',
    16: 'contact_batch_active_lanes', 17: 'contact_batch_point_lane_slots',
    18: 'global_substeps', 19: 'contact_batch_solve_passes',
    20: 'active_manifold_solve_passes', 21: 'active_normal_point_solve_passes',
    22: 'padded_normal_point_solve_passes', 23: 'strike_visits_ours_or_warm_passes_bones',
    24: 'body_substep_integrations', 25: 'body_final_integrations',
    26: 'soft_joints', 27: 'soft_joint_batches', 28: 'soft_joint_warm_visits',
    29: 'soft_joint_biased_solves', 30: 'soft_joint_relaxed_solves',
    31: 'exact_tree_bodies', 32: 'exact_velocity_solve_calls',
    33: 'exact_velocity_body_passes', 34: 'free_body_ccd_launches',
    35: 'joined_body_ccd_launches', 36: 'speculative_miss_checks',
    37: 'speculative_miss_extra_queries', 38: 'events_emitted',
    39: 'neighbor_sort_items', 40: 'prepared_contact_storage_bytes',
    41: 'prepared_contact_batch_bytes', 42: 'persistent_manifold_bytes',
    43: 'body_motion_bytes', 44: 'prepared_joint_batch_bytes',
    45: 'old_refresh_translation_le_3mm', 46: 'global_substep_multiplier',
    47: 'old_refresh_surface_motion_micrometers',
    48: 'old_refresh_translation_micrometers',
    49: 'old_refresh_rotation_bound_micrometers',
    50: 'exact_velocity_constraint_row_passes', 56: 'broad_seekers',
    57: 'persistent_pairs_at_end', 58: 'geometric_pair_queries', 59: 'cached_axis_rejects',
}
DETAIL = ['contact_prepare', 'contact_solve', 'strike_ours_or_warm_bounce_bones',
          'rolling', 'soft_joint_passes', 'exact_tree_velocity', 'exact_tree_position',
          'forces', 'substep_integrate', 'seam_copies', 'final_pose', 'free_ccd',
          'tree_ccd', 'shape_placement', 'unused14', 'unused15']

report = {'method': 'Arithmetic means of all three paired cycle rounds; stage sums are additive. Work comes from a separate count-only run. Detailed probe correction is an overhead estimate, not an uninstrumented timing.',
          'counter_schema': COUNTERS, 'detail_schema': DETAIL,
          'calibration_cycles_per_query': calibration, 'scenes': {}}
for scene in ['heap', 'dolls']:
    out = {'engines': {}, 'paired_rounds': []}
    for engine in ['ours', 'bones']:
        rows = [r for r in stage['rows'] if r['scene'] == scene and r['engine'] == engine]
        cr = next(r for r in count['rows'] if r['scene'] == scene and r['engine'] == engine)
        dr = [r for r in detail['rows'] if r['scene'] == scene and r['engine'] == engine]
        assert len(rows) == len(dr) == 3 and len(cr['counts']) == 240
        for r in rows + dr:
            assert r['positions_sha256'] == cr['positions_sha256'], (scene, engine, 'positions')
            if engine == 'ours':
                assert r['digest'] == cr['digest'], (scene, engine, 'body digest')
        c = [stats.mean(v[i] for v in cr['counts']) for i in range(64)]
        late = [stats.mean(v[i] for v in cr['counts'][-60:]) for i in range(64)]
        for v in cr['counts']:
            assert v[13] == v[10] + v[11], (scene, engine, 'manifold accounting')
            if engine == 'ours':
                assert v[1] == v[2] + v[3] + v[4] + v[5], (scene, 'pair accounting')
            else:
                assert v[1] == v[2] + v[3] + v[5], (scene, 'reference pair accounting')
                assert v[5] == v[58] + v[59], (scene, 'reference geometry accounting')
        fine = [stats.mean(sum(v[i] for v in r['detail']) / 240 for r in dr) for i in range(16)]
        hits = [stats.mean(sum(v[i + 16] for v in r['detail']) / 240 for r in dr) for i in range(16)]
        query = calibration['median']
        fine_corrected = [value - query * n for value, n in zip(fine, hits)]
        phases = [stats.mean(r['stages_cycles'][i] / 240 for r in rows) for i in range(6)]
        whole = stats.mean(r['cycles_per_step'] for r in rows)
        out['engines'][engine] = dict(
            cycles_per_step=whole, stages_cycles=dict(zip(STAGES, phases)),
            unassigned_block_cycles=whole - sum(phases),
            whole_round_range=[min(r['cycles_per_step'] for r in rows), max(r['cycles_per_step'] for r in rows)],
            counts_per_step={name: c[i] for i, name in COUNTERS.items()},
            late_counts_per_step={name: late[i] for i, name in COUNTERS.items()},
            contact_width=8 if engine == 'ours' else 4,
            detail_raw=dict(zip(DETAIL, fine)), detail_hits=dict(zip(DETAIL, hits)),
            detail_less_one_query_per_interval=dict(zip(DETAIL, fine_corrected)),
            detail_whole_raw=stats.mean(r['cycles_per_step'] for r in dr),
            detail_whole_less_two_queries_per_interval=stats.mean(r['cycles_per_step'] for r in dr) - 2 * query * sum(hits),
            note='Query correction includes no claim about cache/code-layout/collector overhead; do not subtract corrected components from the independent stage-only run.',
        )
        if engine == 'ours':
            out['ours_normal_point_passes_priced_at_four_substeps'] = stats.mean(v[21] * 4 / v[18] for v in cr['counts'])
    o, b = [out['engines'][e] for e in ['ours', 'bones']]
    out['cycle_gap'] = o['cycles_per_step'] - b['cycles_per_step']
    out['stage_gaps'] = {name: o['stages_cycles'][name] - b['stages_cycles'][name] for name in STAGES}
    out['block_residual_gap'] = o['unassigned_block_cycles'] - b['unassigned_block_cycles']
    assert abs(sum(out['stage_gaps'].values()) + out['block_residual_gap'] - out['cycle_gap']) < 0.1
    out['narrow_solve_move_share'] = sum(out['stage_gaps'][s] for s in ['narrow', 'solve', 'move']) / out['cycle_gap']
    for n in range(3):
        ro, rb = [next(r for r in stage['rows'] if r['scene'] == scene and r['engine'] == e and r['round'] == n) for e in ['ours', 'bones']]
        gap = ro['cycles_per_step'] - rb['cycles_per_step']
        dif = [(x-y)/240 for x,y in zip(ro['stages_cycles'], rb['stages_cycles'])]
        out['paired_rounds'].append(dict(round=n, cycle_gap=gap, narrow_solve_move_share=sum(dif[i] for i in [1,3,4])/gap))
    report['scenes'][scene] = out
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
print(a.out)
