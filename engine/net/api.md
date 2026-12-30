# API of `net`

This file is generated. Do not edit it. Run `python3 docs/api.py` to write it again.

Multiplayer: what is shared between machines, a server with prediction and lag compensation, rollback for two to four players, and a simulated network to test on. The comment in [`package.blood`](package.blood) says how to begin. These are the 55 types and 109
functions of the package, in the namespace `net`.

| File | What it holds |
|---|---|
| `air` | A network that is not there: datagrams wait, get lost, come twice, come out of order and get damaged, all from one seed |
| `bits` | Bits in and out of a packet |
| `channel` | Two machines that talk over datagrams, which can be lost, doubled, late and out of order |
| `client` | A client |
| `derive` | The derive behind `net.Shared` |
| `door` | How two machines start to talk |
| `frame` | The shared state of a world at one step, as flat words, and the last steps of it |
| `message` | Events and remote calls |
| `past` | Where things were a moment ago, so that a shot hits what the shooter saw |
| `picture` | The picture on a player's screen, and what it is told |
| `players` | Who plays, and what each player does in this step |
| `rehearsal` | A whole match in one process: a server, its clients and the network between them |
| `rollback` | Two to four equal machines that all run the whole game |
| `server` | A server that owns the truth |
| `shared` | Marking what is shared |
| `snapshot` | What a server tells one client about the world, and how the client reads it |
| `solo` | The same game on one machine, without a network |
| `words` | Shared values as flat words |
| `world` | What the network can do with a game's world without knowing its components |

## `air.blood`: A network that is not there: datagrams wait, get lost, come twice, come out of order and get damaged, all from one seed

```blood
/// What a network is like, in one direction.
@derive(Copy, Eq, Show)
pub struct Weather {
    /// Milliseconds from one machine to the other.
    pub delay_ms: f32 = 0.0
    /// Up to this many milliseconds more, at random for each datagram. It changes their order.
    pub jitter_ms: f32 = 0.0
    /// The part of the datagrams that is lost, 0 to 1.
    pub loss: f32 = 0.0
    /// The part that comes twice.
    pub twice: f32 = 0.0
    /// The part that arrives with a wrong bit.
    pub damage: f32 = 0.0
}

/// No delay and no loss.
pub fn Weather.perfect() -> Weather

/// A good line at home: 50 ms there and back.
pub fn Weather.fair() -> Weather

/// Far away over a poor line: 150 ms there and back, with 5 percent loss.
pub fn Weather.rough() -> Weather

/// All datagrams on their way.
pub struct Air {
    pub weather: Weather
    /// How many were sent and how many were lost.
    pub sent: u64 = 0
    pub lost: u64 = 0
    // private state
}

/// An empty network. The same `seed` loses and delays the same datagrams.
pub fn Air.new(weather: Weather, seed: u64) -> Air

/// Puts a datagram on its way from `from` to `d.addr`.
pub fn Air.send(mut a: Air, from: Addr, move d: Datagram)

/// Lets one step of 1/60 s pass.
pub fn Air.tick(mut a: Air)

/// Takes what has arrived at `at`. `Datagram.addr` is the sender.
pub fn Air.arrivals(mut a: Air, at: Addr) -> Vec<Datagram>
```

## `bits.blood`: Bits in and out of a packet

```blood
/// Why bytes from the network were refused.
@derive(Copy, Eq, Show)
pub struct BadPacket {
    /// What was wrong with them.
    pub why: Flaw
}

/// The whole message.
pub fn BadPacket.text(e: BadPacket) -> str

/// What can be wrong with bytes from the network.
@derive(Copy, Eq, Show)
pub enum Flaw {
    /// The packet ends before the value does.
    Short
    /// A value lies outside what its type allows.
    Range
    /// Text that is not UTF-8.
    Text
    /// More items than the reader accepts.
    TooMany
    /// It refers to state that this machine does not have.
    Unknown
}

/// Writes values bit by bit, lowest bit first.
pub struct BitWriter {
    // private state
}

/// An empty packet.
pub fn BitWriter.new() -> BitWriter

/// Writes the low `n` bits of `v`. `n` is at most 32.
pub fn BitWriter.bits(mut w: BitWriter, v: u32, n: u64) requires n <= 32

/// One bit.
pub fn BitWriter.bool(mut w: BitWriter, v: bool)

/// 64 bits.
pub fn BitWriter.u64(mut w: BitWriter, v: u64)

/// A number that is usually small: 5 bits below 16, 10 below 256, and so on up to 80.
pub fn BitWriter.small(mut w: BitWriter, v: u64)

/// Bytes as they are, without their length.
pub fn BitWriter.bytes(mut w: BitWriter, data: [u8])

/// How many bits were written so far.
pub fn BitWriter.len_bits(w: BitWriter) -> u64

/// The packet, filled up with zeros to a whole byte.
pub fn BitWriter.finish(move w: BitWriter) -> Vec<u8>

/// Reads what a `BitWriter` wrote. It never reads past the end and never trusts a length.
pub struct BitReader {
    // private state
}

/// Reads `data` from its first bit.
pub fn BitReader.new(move data: Vec<u8>) -> BitReader

/// How many bits are left.
pub fn BitReader.left(r: BitReader) -> u64

/// Reads `n` bits. `n` is at most 32.
pub fn BitReader.bits(mut r: BitReader, n: u64) -> u32 fails { BadPacket } requires n <= 32

/// One bit.
pub fn BitReader.bool(mut r: BitReader) -> bool fails { BadPacket }

/// 64 bits.
pub fn BitReader.u64(mut r: BitReader) -> u64 fails { BadPacket }

/// Reads what `BitWriter.small` wrote.
pub fn BitReader.small(mut r: BitReader) -> u64 fails { BadPacket }

/// Reads `n` bits that hold a number up to `top`.
pub fn BitReader.upto(mut r: BitReader, n: u64, top: u32) -> u32 fails { BadPacket } requires n <= 32

/// Reads a `small` number that must be at most `most`.
pub fn BitReader.count(mut r: BitReader, most: u64) -> u64 fails { BadPacket }

/// Reads `n` bytes. It looks at how much is left before it makes room for them.
pub fn BitReader.bytes(mut r: BitReader, n: u64) -> Vec<u8> fails { BadPacket }
```

## `channel.blood`: Two machines that talk over datagrams, which can be lost, doubled, late and out of order

```blood
/// Where a datagram goes to or comes from. The platform fills it from the socket's address.
@derive(Copy, Eq, Show)
pub struct Addr {
    pub hi: u64 = 0
    pub lo: u64 = 0
    pub port: u32 = 0
}

/// `net.Addr.v4(192, 168, 0, 7, 4000)`.
pub fn Addr.v4(a: u32, b: u32, c: u32, d: u32, port: u32) -> Addr

/// Bytes for the socket to send, or bytes that arrived. `addr` is the other machine.
pub struct Datagram {
    pub addr: Addr
    pub bytes: Vec<u8>
}

/// No datagram is longer than this many bytes, so none is split on its way.
pub const MOST_DATAGRAM: u64 = 1200

/// What a connection is like.
@derive(Copy, Eq, Show)
pub struct Health {
    /// The time to the other machine and back, in seconds.
    pub round_trip: f32 = 0.0
    /// How much that time varies, in seconds.
    pub jitter: f32 = 0.0
    /// The part of the packets that never arrives, 0 to 1.
    pub loss: f32 = 0.0
    /// Bytes sent and received so far, with the 28 bytes that the network adds to each datagram.
    pub bytes_out: u64 = 0
    pub bytes_in: u64 = 0
}

/// One end of a connection. Call `tick` once a step.
pub struct Channel {
    /// Whole messages that arrived, in order.
    pub arrived: Vec<Vec<u8>> = []
    /// Packets that are now known to have arrived.
    pub acked: Vec<u64> = []
    // private state
}

/// A channel. Both sides know the two keys, and nobody else does. `rate` is the most bytes a second.
pub fn Channel.new(out_key: u64, in_key: u64, rate: f32) -> Channel

/// Lets one step of 1/60 s pass.
pub fn Channel.tick(mut c: Channel)

/// Steps since the last packet arrived.
pub fn Channel.silence(c: Channel) -> u64

/// Delay, loss and bytes so far.
pub fn Channel.health(c: Channel) -> Health

/// Queues a message that arrives once and in order. False when it is too long.
pub fn Channel.say(mut c: Channel, message: [u8]) -> bool

/// Queues a message for the next packet. It may get lost. False when it is too long.
pub fn Channel.mention(mut c: Channel, message: [u8]) -> bool

/// Whether messages wait for their first or their next try.
pub fn Channel.has_news(c: Channel) -> bool

/// A packet that is being written.
pub struct Parcel {
    pub out: BitWriter
    // private state
}

/// The bits that are left in the packet.
pub fn Parcel.room(p: Parcel) -> u64

/// Starts a packet, or answers `.None` when the budget is spent. It puts messages in first, and keeps
/// half of the packet free for `state`.
pub fn Channel.begin(mut c: Channel, state: bool) -> Option<Parcel>

/// Seals the packet. The bytes are ready to send.
pub fn Channel.finish(mut c: Channel, move p: Parcel) -> Vec<u8>

/// Whether `bytes` come from the other end of this channel.
pub fn Channel.owns(c: Channel, bytes: [u8]) -> bool

/// Takes a packet that arrived. The answer reads the state that came with it. `.None` when the packet is
/// not from the other end, came before, or makes no sense. Then nothing changed.
pub fn Channel.open(mut c: Channel, move bytes: Vec<u8>) -> Option<BitReader>
```

## `client.blood`: A client

```blood
/// How a client looks. Set it before `connect`.
pub struct View {
    /// Seconds until half of a correction is gone from the screen.
    pub smooth: f32 = 0.05
    /// A correction further than this jumps at once, in units of the world.
    pub snap: f32 = 1000000.0
    /// Seconds that the others are shown later than needed. More hides more loss.
    pub extra_delay: f32 = 0.0
}

/// How far a client is.
@derive(Copy, Eq, Show)
pub enum Stage {
    /// `connect` was not called yet, or the player left.
    Idle
    Calling
    /// Connected. The match has not begun.
    Lobby
    Playing
    /// The server said no, or cannot be reached. `Client.refusal` says why.
    Refused
}

/// What a client did so far.
@derive(Copy, Eq, Show)
pub struct ClientCount {
    /// How often the server's state of this player's entities differed from the prediction.
    pub corrections: u64 = 0
    /// The furthest that a correction moved something.
    pub worst: f32 = 0.0
    /// Steps that ran again.
    pub replayed: u64 = 0
    /// Snapshots that arrived.
    pub snapshots: u64 = 0
    pub refused: u64 = 0
    /// How often the connection was lost and made again.
    pub reconnects: u64 = 0
}

/// A game that a client plays on a server.
pub struct Client<G> {
    /// What is on the screen. `update`, `late_update` and `draw` run on it.
    pub game: G
    pub view: View
    pub count: ClientCount
    // private state
}

/// Calls a server. `name` is what the others see, up to 32 bytes.
pub fn Client.connect<G>(mut c: Client<G>, to: Addr, name: str)

/// Leaves the match. The server frees the place at once.
pub fn Client.leave<G>(mut c: Client<G>)

/// Tells the lobby that this player is ready, or not any more.
pub fn Client.set_ready<G>(mut c: Client<G>, ready: bool)

/// Hands the client a datagram that arrived.
pub fn Client.receive<G>(mut c: Client<G>, move d: Datagram)

/// Takes the datagrams that the client wants to send.
pub fn Client.outgoing<G>(mut c: Client<G>) -> Vec<Datagram>

/// How far the connection is.
pub fn Client.stage<G>(c: Client<G>) -> Stage

/// Why the server said no, as a sentence for the player.
pub fn Client.refusal<G>(c: Client<G>) -> Option<str>

/// Everyone in the match or in its lobby.
pub fn Client.guests<G>(c: Client<G>) -> Vec<Guest>

/// This player's number, once connected.
pub fn Client.me<G>(c: Client<G>) -> Option<Player>

/// What the connection to the server is like.
pub fn Client.health<G>(c: Client<G>) -> Health

/// The step that this client has predicted.
pub fn Client.steps<G>(c: Client<G>) -> u64

/// The server's step at which this client shows the others.
pub fn Client.shown_steps<G>(c: Client<G>) -> f32

/// The local entity for one of the server's, by the index it has there.
pub fn Client.local<G>(c: Client<G>, server_index: u64) -> Option<sack.Id>
```

## `derive.blood`: The derive behind `net.Shared`

```blood
/// Writes `net.Shared` for a struct of numbers or for an enum without payloads.
pub fn derive_shared(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `door.blood`: How two machines start to talk

```blood
/// The longest name of a player, in bytes.
pub const MOST_NAME: u64 = 32

/// Why a connection was refused or ended.
@derive(Eq, Show)
pub enum Refusal {
    /// Every place in the match is taken.
    Full
    /// The match does not take new players now.
    Closed
    /// The other side runs another version of the game. `what` says what differs.
    OtherBuild { what: str }
    /// Nobody answered.
    Silence
    /// The other side sent this player away.
    SentAway
    /// The other side sent something that this game cannot read.
    Garbled
}

/// The refusal as a sentence for the player.
pub fn Refusal.text(r: Refusal) -> str

/// The side that waits for callers. It remembers nobody, so callers cost it nothing.
pub struct Door {
    // private state
}

/// A caller who proved where they are.
pub struct Caller {
    pub addr: Addr
    pub name: str
    /// Not 0 when the caller was here before.
    pub pass: u64
    // private state
}

/// The side that calls.
pub struct Call {
    // private state
}
```

## `frame.blood`: The shared state of a world at one step, as flat words, and the last steps of it

```blood
/// The shared state after one step.
pub struct Frame {
    // private state
}
```

## `message.blood`: Events and remote calls

```blood
/// Something that is said once. Unlike `net.Shared` it can hold text, lists and payloads.
@deriver(net.derive_message)
pub trait Message {
    /// The type in words, for the check that both sides mean the same.
    fn describe(mut out: str)
    fn pack(x: Self, mut out: BitWriter)
    fn unpack(mut r: BitReader) -> Self from {} fails { BadPacket }
}

/// The longest text in a message, in bytes.
pub const MOST_TEXT: u64 = 1024

/// The longest list in a message.
pub const MOST_ITEMS: u64 = 1024

/// The longest message, in bytes.
pub const MOST_BYTES: u64 = 65536

/// Writes `net.Message` for a struct or an enum.
pub fn derive_message(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```

## `past.blood`: Where things were a moment ago, so that a shot hits what the shooter saw

```blood
/// The last states of one component type. A resource of the world, filled by `net.remember`:
///
/// `@net.Online(local: true) pub past: net.Past<Boat> = net.Past.new()`
pub struct Past<C> {
    // private state
}

/// Nothing kept yet.
pub fn Past.new<C>() -> Past<C>

/// Keeps the state of this step. Call it once, at the end of `fixed_update`. It does nothing on a client
/// or among equal peers, where nothing is rewound.
pub fn remember<C: std.Clone + Storable, I>(mut past: Past<C>, now: sack.Store<C>, players: Players<I>, time: sack.Time)

/// The state of `e` at `step`, between two steps where needed. `.None` for `step` means now, and so does
/// a step that is not kept.
pub fn Past.at<C: Shared + std.Clone + Storable>(past: Past<C>, now: sack.Store<C>, e: sack.Id, step: Option<f32>) -> Option<C>
```

## `picture.blood`: The picture on a player's screen, and what it is told

```blood
/// What the picture was told. A step that runs again sends its events again, and this knows them.
@derive(sack.Saved)
pub struct Told {
    // private state
}

/// One event of the server on its way to the clients.
pub struct Post {
    // private state
}

/// The shared events of one step.
pub struct Posts {
    // private state
}
```

## `players.blood`: Who plays, and what each player does in this step

```blood
/// One player of a match, by number.
@derive(Copy, Eq, Show, sack.Dump)
pub struct Player { pub number: u32 = 0 }

/// A match has at most this many players.
pub const MOST_PLAYERS: u64 = 64

/// Which player steers an entity. The player's own machine moves the entity at once and does not wait
/// for the server.
@derive(Copy, sack.Component)
pub struct Owner { pub player: Player }

/// `owner: net.Owner.of(p)`.
pub fn Owner.of(player: Player) -> Owner

/// What this machine is in the match.
@derive(Copy, Eq, Show, sack.Dump)
pub enum Role {
    /// No network. One machine runs the game for all players.
    Alone
    /// It owns the truth.
    Server
    /// It predicts its own player and shows the others as the server reports them.
    Client
    /// One of a few equals that all run the whole game.
    Peer
}

/// The players of the match and their input. A multiplayer world has exactly one, as a resource:
///
/// `pub players: net.Players<Steer> = net.Players.new(Steer {})`
pub struct Players<I> {
    /// What the player at this machine does. A system in `update` sets it from `sack.Input`.
    pub mine: I
    // private state
}

/// Players of a match. `idle` is the input of a player who does nothing.
pub fn Players.new<I: std.Clone>(idle: I) -> Players<I>

/// Every player who is here, by number.
pub fn Players.all<I>(ps: Players<I>) -> Vec<Player>

/// How many are here.
pub fn Players.len<I>(ps: Players<I>) -> u64

/// Whether `p` is here.
pub fn Players.here<I>(ps: Players<I>, p: Player) -> bool

/// The players who came in this step. A client never sees one, because the server adds their entities.
pub fn Players.joined<I>(ps: Players<I>) -> Vec<Player>

/// The players who left for good in this step. The game takes away what was theirs.
pub fn Players.left<I>(ps: Players<I>) -> Vec<Player>

/// What `p` does in this step. The idle input when `p` is not here.
pub fn Players.input<I: std.Clone + Storable>(ps: Players<I>, p: Player) -> I

/// What `p` did in the step before. A button that is down now and was not before has just been
/// pressed.
pub fn Players.before<I: std.Clone + Storable>(ps: Players<I>, p: Player) -> I

/// The step that `p` had on the screen, for `net.Past`. `.None` means now.
pub fn Players.sees<I>(ps: Players<I>, p: Player) -> Option<f32>

/// The player at this machine. A server has none.
pub fn Players.me<I>(ps: Players<I>) -> Option<Player>

/// The step of the match, the same number on every machine. In `fixed_update` it is `time.tick`. In the
/// other hooks `cx.time` is the clock of this machine, so a countdown on the screen uses this:
/// `(night.ends - players.step()) / 60`.
pub fn Players.step<I>(ps: Players<I>) -> u64

/// What this machine is in the match.
pub fn Players.role<I>(ps: Players<I>) -> Role

/// Whether this step runs again, to correct a prediction. A game seldom needs to ask: what must happen
/// once, such as a sound or sparks, belongs in `update` and hangs on an event.
pub fn Players.replaying<I>(ps: Players<I>) -> bool

/// Sends a message to `to`, or to everyone with `.None`. It arrives once, and in order. From a client
/// it goes to the server.
pub fn Players.tell<I, M: Message>(mut ps: Players<I>, to: Option<Player>, m: M)

/// `tell` without the promise that it arrives. For what is stale a moment later.
pub fn Players.mention<I, M: Message>(mut ps: Players<I>, to: Option<Player>, m: M)

/// A message that arrived, and who sent it. `.None` is the server.
pub struct Heard<M> {
    pub from: Option<Player>
    pub said: M
}

/// Takes the messages of type `M` that arrived. A message that does not read as an `M` is dropped.
///
/// A server hears them in `fixed_update`. The machine of a player hears them in `update`, because a step
/// that runs again must not depend on when a message came.
pub fn Players.hear<I, M: Message + Storable>(mut ps: Players<I>) -> Vec<Heard<M>>

/// What a session tells the world's `net.Players` before a step.
pub struct Exchange {
    // private state
}

/// Mail between a session and the world.
pub struct Mail {
    // private state
}
```

## `rehearsal.blood`: A whole match in one process: a server, its clients and the network between them

```blood
/// Who takes part in a rehearsal, and over what network.
pub struct Cast {
    pub clients: u64 = 2
    pub weather: Weather = Weather {}
    pub seed: u64 = 1
}

/// A server and its clients over a simulated network.
pub struct Rehearsal<G> {
    pub server: sack.Sim<Server<G>>
    pub clients: Vec<sack.Sim<Client<G>>>
    pub air: Air
}

/// Where the server of a rehearsal is.
pub const STAGE_DOOR: Addr = Addr { hi: 0, lo: 1, port: 4000 }

/// Where client `i` of a rehearsal is.
pub fn seat_addr(i: u64) -> Addr

/// Starts a server and clients that call it at once.
pub fn rehearse<G: sack.Game + sack.World + Online + std.Clone + Storable>(how: Cast = Cast {}) -> Rehearsal<G>

/// One more client, who calls the server now.
pub fn Rehearsal.add_client<G: sack.Game + sack.World + Online + std.Clone + Storable>(mut t: Rehearsal<G>)

/// Runs everyone for `n` steps.
pub fn Rehearsal.step<G: sack.Game + sack.World + Online + std.Clone + Storable>(mut t: Rehearsal<G>, n: u64)

/// Equal peers over a simulated network, for a game that uses `net.Peer`.
pub struct PeerRehearsal<G> {
    pub peers: Vec<sack.Sim<Peer<G>>>
    pub air: Air
}

/// Starts a match of two to four peers in one process.
pub fn rehearse_peers<G: sack.Game + sack.World + Online + std.Clone + Storable>(how: Cast = Cast {}) -> PeerRehearsal<G>
    requires how.clients >= 2 && how.clients <= 4

/// Runs everyone for `n` steps.
pub fn PeerRehearsal.step<G: sack.Game + sack.World + Online + std.Clone + Storable>(mut t: PeerRehearsal<G>, n: u64)

/// Runs only peer `i` for one step, so a test can stop a machine.
pub fn PeerRehearsal.run_one<G: sack.Game + sack.World + Online + std.Clone + Storable>(mut t: PeerRehearsal<G>, i: u64)
```

## `rollback.blood`: Two to four equal machines that all run the whole game

```blood
/// How a match among peers runs. Every machine needs the same `delay`.
pub struct Pace {
    /// Steps between a player's input and its effect, on every machine. 2 hides 33 ms.
    pub delay: u64 = 2
    /// The most steps to go back. A machine that would need more waits for the others.
    pub most_back: u64 = 8
    /// Seconds without a packet until a player is out.
    pub silence: f32 = 4.0
}

/// Two machines that ran the same input and do not have the same world.
@derive(Eq, Show)
pub struct Desync {
    /// The first step after which they differ.
    pub step: u64
    /// The machine that differs from this one.
    pub player: Player
    /// The first type that differs, in the order the world declares them. `Entities` stands for the
    /// list of the living.
    pub what: str
}

/// The desync as a sentence for the developer.
pub fn Desync.text(d: Desync) -> str

/// What a peer did so far.
@derive(Copy, Eq, Show)
pub struct PeerCount {
    /// How often it went back, and how many steps it ran again.
    pub rollbacks: u64 = 0
    pub replayed: u64 = 0
    /// The furthest it went back.
    pub worst: u64 = 0
    /// Steps in which it waited for the others.
    pub waited: u64 = 0
}

/// A game that a few equal machines run together.
pub struct Peer<G> {
    /// What is on the screen. `update`, `late_update` and `draw` run on it.
    pub game: G
    pub pace: Pace
    pub count: PeerCount
    /// The first difference that was found. The match should end.
    pub desync: Option<Desync>
    // private state
}

/// Starts a match among `players`, whose addresses every machine lists in the same order. This machine is
/// number `me`. `seed` is the same everywhere, so a lobby deals it out. The match runs once all are
/// connected.
pub fn Peer.meet<G: std.Clone + Storable>(mut p: Peer<G>, players: Vec<Addr>, me: u64, seed: u64)
    requires players.len() >= 1 && players.len() <= MOST_PEERS && me < players.len()

/// Hands the peer a datagram that arrived.
pub fn Peer.receive<G>(mut p: Peer<G>, move d: Datagram)

/// Takes the datagrams that the peer wants to send.
pub fn Peer.outgoing<G>(mut p: Peer<G>) -> Vec<Datagram>

/// Whether the match runs. Before, the machines still look for each other.
pub fn Peer.running<G>(p: Peer<G>) -> bool

/// Why another machine does not want to play, such as another version of the game. Of two machines the
/// one with the higher number learns it.
pub fn Peer.refusal<G>(p: Peer<G>) -> Option<str>

/// The steps that this machine has run.
pub fn Peer.steps<G>(p: Peer<G>) -> u64

/// The steps that nothing can change any more.
pub fn Peer.sure_steps<G>(p: Peer<G>) -> u64

/// The checksum of the world after `step`, while it is kept and once it is sure.
pub fn Peer.sum_at<G>(p: Peer<G>, step: u64) -> Option<u64>

/// What the connection to `player` is like.
pub fn Peer.health<G>(p: Peer<G>, player: Player) -> Option<Health>
```

## `server.blood`: A server that owns the truth

```blood
/// What a server allows. Set it before the first step: `t.world.rules.players = 4`.
pub struct Rules {
    /// The most players at once, up to 64.
    pub players: u64 = 8
    /// Steps between two snapshots. 2 is 30 snapshots a second.
    pub snapshot_every: u64 = 2
    /// The most bytes a second to one client.
    pub bytes_per_second: u64 = 32000
    /// How far back a shot may reach, in seconds. See `net.Past`.
    pub rewind: f32 = 0.3
    /// Seconds without a packet until a player counts as away.
    pub silence: f32 = 5.0
    /// Seconds that the place of a player who is away stays theirs.
    pub keep_place: f32 = 30.0
    /// Whether players can come in while the match runs.
    pub join_late: bool = true
    /// Whether the match waits for `Server.begin`, or until every player is ready. Until then the
    /// game stands still, and players can come and go.
    pub lobby: bool = false
}

/// A player, as the server and every client see them.
@derive(Eq, Show, Message)
pub struct Guest {
    pub player: Player
    pub name: str
    /// Said `ready` in the lobby.
    pub ready: bool
    /// False while the connection is lost. The place is kept for a while.
    pub here: bool
}

/// What a server did so far.
@derive(Copy, Eq, Show)
pub struct ServerCount {
    /// Steps in which the input of a player had not come in time.
    pub missed_inputs: u64 = 0
    /// Datagrams that were damaged, false or from nobody.
    pub refused: u64 = 0
}

/// A game that a server runs for its clients.
pub struct Server<G> {
    pub game: G
    pub rules: Rules
    pub count: ServerCount
    // private state
}

/// Hands the server a datagram that arrived.
pub fn Server.receive<G>(mut s: Server<G>, move d: Datagram)

/// Takes the datagrams that the server wants to send.
pub fn Server.outgoing<G>(mut s: Server<G>) -> Vec<Datagram>

/// Sets the secret that keeps false addresses out. A public server takes 64 bits from the system's
/// random source here before it starts. Without it the secret follows from the seed of the run.
pub fn Server.set_secret<G>(mut s: Server<G>, secret: u64)

/// Everyone who has a place, by number.
pub fn Server.guests<G>(s: Server<G>) -> Vec<Guest>

/// What the connection to `p` is like.
pub fn Server.health<G>(s: Server<G>, p: Player) -> Option<Health>

/// How many steps the match has run.
pub fn Server.steps<G>(s: Server<G>) -> u64

/// Starts the match of a lobby.
pub fn Server.begin<G>(mut s: Server<G>)

/// Ends the connection to `p` and frees the place. The game sees them leave, and the same client cannot
/// come back to this match.
pub fn Server.send_away<G>(mut s: Server<G>, p: Player)
```

## `shared.blood`: Marking what is shared

```blood
/// A value that other machines see: `@derive(sack.Component, net.Shared)` on a component,
/// `@derive(sack.Dump, net.Shared)` on a resource or on a player's input. It is a struct of numbers,
/// flags, vectors and other shared types, or an enum without payloads, so it has a fixed size. Text
/// and lists travel as a `net.Message`.
@deriver(net.derive_shared, attrs: net.Precision, outputs: ["default", "impl net.Online for {T}"], uses: [net.Online])
pub trait Shared {
    /// Lists the words of this type and says what they are.
    fn layout(mut out: Layout)
    /// How many words the type takes.
    fn width() -> u64
    /// Writes the value as words.
    fn lower(x: Self, mut out: Words)
    /// Reads the value back. The words were checked against the layout before.
    fn raise(mut from: Words) -> Self from {}
    /// `now`, moved by `k` times the way from `should` to `was`. Whole numbers and flags stay `now`.
    /// `ease(a, b, a, 0.5)` is half way from `a` to `b`.
    fn ease(now: Self, was: Self, should: Self, k: f32) -> Self from {}
    /// The largest difference between two numbers of `a` and `b` that move smoothly.
    fn apart(a: Self, b: Self) -> f32
}

/// How a field travels: `@net.Shared(within: "0.01", range: "-100..100")`.
pub struct Precision {
    /// How far the value that arrives may be off, such as `"0.01"`. Without it a number travels as it
    /// is, in 32 bits.
    within: str = ""
    /// The values the field can have, such as `"-100..100"`. Fewer values need fewer bits. A value
    /// outside arrives as the nearest end.
    range: str = ""
    /// The number is an angle in radians. It wraps round, and it turns the short way.
    angle: bool = false
    /// The field jumps to a new value instead of moving there.
    jump: bool = false
}
```

## `snapshot.blood`: What a server tells one client about the world, and how the client reads it

```blood
/// The most entities that one world shares.
pub const MOST_ENTITIES: u64 = 65535
```

## `solo.blood`: The same game on one machine, without a network

```blood
/// Runs a multiplayer game for the players at this machine. A menu's "play alone" uses it, and a test
/// compares a match over a network with it: the same seed and the same input give the same world.
pub struct Solo<G> {
    /// What is on the screen. `update`, `late_update` and `draw` run on it.
    pub game: G
    // private state
}

/// How many play, and the seed of the match.
pub fn Solo.seat<G>(mut s: Solo<G>, players: u64, seed: u64)

/// Sets what a player other than the first does from now on. The first one does `players.mine`.
pub fn Solo.play<G, I: Shared>(mut s: Solo<G>, p: Player, input: I)

/// How many steps the match has run.
pub fn Solo.steps<G>(s: Solo<G>) -> u64
```

## `words.blood`: Shared values as flat words

```blood
/// One word of a shared value: how many bits it needs and what it may hold.
@derive(Copy, Eq)
pub struct Slot {
    /// Bits on the wire, at most 32.
    pub bits: u64
    /// The largest value a stranger may send.
    pub top: u32
    /// The word is the raw bits of an `f32`, which must be finite.
    pub float: bool = false
    /// The word is a number with a precision. Its exact form is the raw bits of an `f32`.
    pub fine: bool = false
}

/// What a shared type looks like on the wire. `Shared.layout` fills it.
pub struct Layout {
    pub slots: Vec<Slot> = []
    /// The type in words, for a person who compares two versions, and for the version check.
    pub text: str = ""
}

/// The layout of `T`.
pub fn layout_of<T: Shared>() -> Layout

/// Words with a cursor. `Shared.lower` writes at the cursor and `Shared.raise` reads there.
pub struct Words {
    // private state
}
```

## `world.blood`: What the network can do with a game's world without knowing its components

```blood
/// One shared type of a world.
pub struct Part {
    /// The type's name: `Ship`.
    pub name: str
    pub layout: Layout
    /// A single value of the world, and not a component.
    pub resource: bool
}

/// Every shared type of a world, in the order the world declares them, and its input.
pub struct Layouts {
    pub parts: Vec<Part> = []
    pub input: Layout = Layout {}
    /// Which part is `net.Owner`.
    pub owner: Option<u64> = .None
    /// The shared events: the name and the shape of each type.
    pub events: Vec<(str, str)> = []
}

/// The layouts of `G`.
pub fn layouts_of<G: Online>() -> Layouts

/// One number that differs when anything about the shared types differs.
pub fn Layouts.hash(l: Layouts) -> u64

/// A world that can be played over a network: `@derive(sack.World, net.Online)`.
///
/// Every `sack.Store` of a component with `net.Shared`, every resource with `net.Shared`, and every
/// `sack.State` whose enum has `net.Shared`, is seen by all players. The world needs one `net.Players<I>`, where `I` is the input of a player, and one
/// `sack.Store<net.Owner>`, which says who steers what. A part can hold stores that are shared too.
///
/// It also needs `net.Interest`, which says what a player may see: `impl net.Interest for Duel {}` for everything.
@deriver(net.derive_online, attrs: net.WorldField)
pub trait Online {
    fn layouts(mut out: Layouts) {}
    fn spawn(mut w: Self) -> Option<sack.Id> { .None }
    fn mark(w: Self, mut f: Frame) {}
    fn fill(w: Self, mut f: Frame) {}
    fn has(w: Self, part: u64, e: sack.Id) -> bool { false }
    /// The derive of a world asks `net.Interest`, always.
    fn interest(w: Self, p: Player, e: sack.Id) -> f32 { 1.0 }
    fn lower(w: Self, part: u64, e: Option<sack.Id>, mut out: Words) {}
    fn raise(mut w: Self, part: u64, e: Option<sack.Id>, mut from: Words) {}
    fn blend(mut w: Self, part: u64, e: sack.Id, mut a: Words, mut b: Words, k: f32) {}
    fn nudge(mut w: Self, part: u64, e: sack.Id, mut was: Words, mut should: Words, k: f32) {}
    fn apart(w: Self, part: u64, e: sack.Id, mut other: Words) -> f32 { 0.0 }
    fn lose(mut w: Self, part: u64, e: sack.Id) {}
    fn seat(mut w: Self, x: Exchange) {}
    fn input(w: Self, idle: bool, mut out: Words) {}
    fn mail(mut w: Self, mut m: Mail) {}
    fn carry(mut w: Self, mut from: Self) {}
    fn show(mut next: Self, mut old: Self) {}
    fn tell(w: Self, mut picture: Self, mut told: Told, step: u64) {}
    fn post(w: Self, mut out: Posts) {}
    fn deliver(mut picture: Self, p: Post, mut told: Told) {}
    fn digest(w: Self, mut out: Digest) {}
}

/// What a player may see. Every game with `net.Online` says it, because what is sent to a player can be read by them,
/// also when their screen does not show it. In a game without secrets that is one line, and everybody sees everything:
///
/// `impl net.Interest for Duel {}`
///
/// A game with secrets answers for each entity:
///
/// ```blood
/// impl net.Interest for Duel {
/// fn interest(w: Duel, p: net.Player, e: sack.Id) -> f32 { if w.hand.get(e) is .Some(h) && h.of != p { 0.0 } else { 1.0 } }
/// }
/// ```
pub trait Interest {
    /// How much `p` wants to know about an entity. 0 hides it from that player, and a bigger number sends it more
    /// often when not everything fits.
    fn interest(w: Self, p: Player, e: sack.Id) -> f32 { 1.0 }
}

/// What a world says about one of its fields.
pub struct WorldField {
    /// On a store of one of the engine's own components it shares the store:
    /// `@net.Online(shared: true) pub transform: sack.Store<sack.Transform2>`.
    ///
    /// On `sack.Events` it sends each event of the server to every client, whose `update`,
    /// `late_update` and `draw` then hear it like one of their own. The event also derives `net.Message`.
    shared: bool = false
    /// The field belongs to this machine alone, such as a menu that is open. `update` can change it for
    /// good. A corrected prediction or a rollback leaves it as it is, and checksums skip it.
    local: bool = false
}

/// A checksum for each component type and resource of a world.
pub struct Digest {
    /// The names of the types, in the order the world declares them.
    pub names: Vec<str> = []
    pub sums: Vec<u64> = []
}

/// The checksums of `w`. Two machines that agree on them have the same world.
pub fn digest_of<G: Online>(w: G) -> Digest

/// All checksums as one.
pub fn Digest.sum(d: Digest) -> u64

/// The first type that differs.
pub fn Digest.first_difference(a: Digest, b: Digest) -> Option<str>

/// Writes `net.Online` for a world.
pub fn derive_online(s: std.meta.Schema) -> std.meta.DerivePlan fails { std.meta.Refused }
```
