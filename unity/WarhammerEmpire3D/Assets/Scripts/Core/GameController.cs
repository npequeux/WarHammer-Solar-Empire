using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace WarhammerEmpire
{
    public sealed class GameController : MonoBehaviour
    {
        public GameState State;
        public GalaxyView Galaxy;
        public BattleView Battle;
        public int SelectedSystem = -1;
        public int SelectedFleet = -1;
        public bool Targeting;
        public string Mode = "map"; // map | tech | help | gameover
        public int BattleSpeed = 1;
        public string Notice = "";
        float _noticeTime;

        public string Player { get { return State.Player; } }

        void Awake()
        {
            State = GameState.NewGame(1337);
            SelectedSystem = State.GetEmpire(Player).Capital;
            var go = new GameObject("GalaxyView");
            Galaxy = go.AddComponent<GalaxyView>();
            Galaxy.Build(State, this);
        }

        void Update()
        {
            if (_noticeTime > 0) _noticeTime -= Time.deltaTime;
            if (UnityEngine.Input.GetKeyDown(KeyCode.Space) && Battle == null) EndTurn();
            if (UnityEngine.Input.GetKeyDown(KeyCode.T))
                Mode = Mode == "tech" ? "map" : "tech";
            if (UnityEngine.Input.GetKeyDown(KeyCode.H))
                Mode = Mode == "help" ? "map" : "help";
            if (UnityEngine.Input.GetKeyDown(KeyCode.Escape))
            {
                if (Targeting) { Targeting = false; Say("Orders cancelled"); }
                else if (Mode != "map") Mode = "map";
                else if (Battle != null) BattleSpeed = BattleSpeed == 1 ? 2 : 1;
            }
            if (State.GameOver != null) Mode = "gameover";
        }

        public void Say(string msg)
        {
            Notice = msg;
            _noticeTime = 2.5f;
        }

        public bool NoticeVisible { get { return _noticeTime > 0; } }

        public void SelectSystem(int sid)
        {
            SelectedSystem = sid;
            var fl = State.SystemFleets(sid).Where(f => f.Owner == Player).ToList();
            SelectedFleet = fl.Count > 0 ? fl[0].Id : -1;
            if (Targeting && SelectedFleet >= 0)
            {
                string why;
                if (State.MoveFleet(SelectedFleet, sid, out why)) Say(why);
                Targeting = false;
            }
            Say(State.System(sid).Name);
        }

        public void EndTurn()
        {
            if (Battle != null || State.GameOver != null) return;
            foreach (string fid in GameData.FactionOrder)
                if (fid != Player) GameAI.TakeTurn(State, fid);
            var events = State.AdvanceTurn();
            foreach (var ev in events)
            {
                if (ev == null) continue;
                bool involvesPlayer = ev.Attacker == Player || ev.Defender == Player;
                if (involvesPlayer && ev.Defenders.Any(State.Fleets.ContainsKey))
                    StartBattle(ev);
                else
                {
                    var result = State.ResolveBattle(ev);
                    Say(result.Captured ? "System captured" : "Battle resolved");
                }
            }
            if (Battle == null) State.FinishTurn();
            Galaxy.RebuildFleets();
        }

        void StartBattle(BattleEvent ev)
        {
            var go = new GameObject("BattleView");
            Battle = go.AddComponent<BattleView>();
            Battle.Start(this, ev);
            Mode = "map";
        }

        public void EndBattle(BattleEvent ev,
            Dictionary<int, Dictionary<string, int>> lossesA,
            Dictionary<int, Dictionary<string, int>> lossesD,
            bool playerDefeat)
        {
            var result = State.ApplyBattle(ev, lossesA, lossesD);
            Say(result.Captured ? "Victory - system captured" : "Battle concluded");
            if (Battle != null)
            {
                Destroy(Battle.gameObject);
                Battle = null;
            }
            var remaining = State.PendingBattles.Where(b => !object.ReferenceEquals(b, ev)).ToList();
            State.PendingBattles.Clear();
            foreach (var b in remaining)
            {
                bool involvesPlayer = b.Attacker == Player || b.Defender == Player;
                if (involvesPlayer && b.Defenders.Any(State.Fleets.ContainsKey))
                {
                    StartBattle(b);
                    return;
                }
                State.ResolveBattle(b);
            }
            State.FinishTurn();
            Galaxy.RebuildFleets();
        }

        public bool Build(string bid)
        {
            string why;
            bool ok = State.QueueBuilding(Player, SelectedSystem, bid, out why);
            Say(why);
            return ok;
        }

        public bool Produce(string sid)
        {
            string why;
            bool ok = State.QueueShip(Player, SelectedSystem, sid, out why);
            Say(why);
            return ok;
        }

        public void Research(string tid)
        {
            string why;
            bool ok = State.SetResearch(Player, tid, out why);
            Say(why);
            if (ok) Mode = "map";
        }

        public void OrderMove()
        {
            if (SelectedFleet >= 0) { Targeting = true; Say("Select a destination system"); }
            else Say("Select one of your fleets first");
        }

        public void Focus()
        {
            if (SelectedSystem >= 0) Galaxy.Focus(SelectedSystem, 4f);
        }

        public void NewGame()
        {
            if (Galaxy != null && Galaxy.gameObject != null) Destroy(Galaxy.gameObject);
            var go = new GameObject("GalaxyView_New");
            var g = go.AddComponent<GalaxyView>();
            var state = GameState.NewGame(Random.Range(1, 2000000));
            g.Build(state, this);
            State = state;
            Galaxy = g;
            SelectedSystem = State.GetEmpire(Player).Capital;
            SelectedFleet = -1;
            Mode = "map";
        }
    }
}
