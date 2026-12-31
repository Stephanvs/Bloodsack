// Convenience entry for the same generated build as sack build --web.
import { spawnSync } from 'node:child_process';
const [folder = 'examples/swarm', out = 'build/web/swarm'] = process.argv.slice(2);
const result = spawnSync(process.env.BLOOD || 'blood', ['run', 'sack_tool.main', '--', 'build', folder, '--web', '--out', out], { stdio: 'inherit', windowsHide: true });
if (result.error) throw result.error;
process.exit(result.status || 0);
