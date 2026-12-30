
## Tom's Log

- psql -h 127.0.0.1 -p 5432 -U postgres -d miniProf

### Seeding

```bash
┌──[qubis@raspberrypi]─[~/projects/miniProf] (master)
└─$ uv run --env-file .env src/miniprof/entities/seeds/prompt_events.py
Thread finished in 12.9512 seconds
Thread finished in 13.5535 seconds
Thread finished in 13.7063 seconds
Thread finished in 13.8922 seconds
Thread finished in 14.2132 seconds
Thread finished in 14.7169 seconds
Thread finished in 15.1449 seconds
Thread finished in 15.3727 seconds
Thread finished in 15.5180 seconds
Thread finished in 15.9299 seconds
Execution time: 15.9608 seconds.
```

With the process pool execution, seeding was dropped from ~69 seconds to ~15
The initial gaps for the seeding were:

- Each PSQL connection allows for one COPY to run at a time, even with threads everything was being serialized
- Even if giving each thread its own connection the function used Faker and choices methods which run 100% on the CPU, the GIL when reaching
  those methods was blocking its usage for other threads

Solution:

- Use processes each process has its own PSQL connection, the main process runs the Faker methods, the others just pick from the pre generated data
- Another improvement was using timedelta for computing timestamps
- add the __main__ guard required by windows and OSX for the processes pool executor, child processes do not re run the table setup
