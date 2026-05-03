__attribute__((export_name("entry")))
int entry() {
    int x = 42;
    int y = 15;
    return (x & y) ^ (x | y);
}