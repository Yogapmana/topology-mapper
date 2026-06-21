import { Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { useUiStore } from "@/store";

export function SearchBar() {
  const { search, setSearch } = useUiStore();

  return (
    <div className="relative">
      <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
      <Input
        placeholder="Search by IP, MAC, hostname, vendor…"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="pl-10"
      />
    </div>
  );
}
